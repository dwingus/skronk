#-------------------------------------------------------------------------------
# takeover.py
#
# Skronk Potentiometer Pickup / Soft Takeover ("Catch" / "Hook")
# Prevents knob jumps after RNBO preset or patch loads with 20x4 LCD feedback
#
#-------------------------------------------------------------------------------
# pylint: disable = bare-except
#-------------------------------------------------------------------------------


#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from threading import Lock, Timer
from time      import monotonic


#-------------------------------------------------------------------------------
# takeover class
#-------------------------------------------------------------------------------
class takeover():

    # catch tolerance in normalized 0.0..1.0 units (3 steps at mcp3208 steps=200)
    TOLERANCE        = 0.015

    # brief settle window after boot before enabling ADC sends
    BOOT_SETTLE_SEC  = 0.30

    # delay after preset/patch load command before querying RNBO OSCQuery params
    PRESET_SYNC_SEC  = 0.08
    PATCH_SYNC_SEC   = 0.20

    # constructor
    def __init__( self, system ):

        self.system      = system
        self._lock       = Lock()

        # per-channel state (channels 1..16)
        self._targets    = {}      # ch -> preset target value (0.0..1.0)
        self._locked     = {}      # ch -> True while waiting to catch target
        self._prev       = {}      # ch -> last physical pot value seen (0.0..1.0)

        # sync / boot coordination
        self._boot_until = monotonic() + self.BOOT_SETTLE_SEC
        self._syncing    = False
        self._sync_gen   = 0
        self._timer      = None
        self._stopped    = False

    # _read_hw - read current filtered physical pot position for channel 1..16
    def _read_hw( self, channel ):
        try :
            if 1 <= channel <= 8 :
                return float( self.system.adc1.value[ channel - 1 ] )
            if 9 <= channel <= 16 :
                return float( self.system.adc2.value[ channel - 9 ] )
        except :
            pass
        return self._prev.get( channel, 0.0 )

    # _format_pickup - build exact 20-char LCD Row 1 pickup guide
    def _format_pickup( self, channel, value, target ):
        diff = target - value
        dist = abs( diff )

        if diff > 0.0 :
            # knob is below target -> turn clockwise (right)
            if   dist > 0.25 : arrows = '>>>'
            elif dist > 0.08 : arrows = ' >>'
            else             : arrows = '  >'
        else :
            # knob is above target -> turn counter-clockwise (left)
            if   dist > 0.25 : arrows = '<<<'
            elif dist > 0.08 : arrows = '<< '
            else             : arrows = '<  '

        return f'K{ channel :<2d} { arrows } { target :4.2f}  ({ value :4.2f})'[ : 20 ]

    # _format_hook - build exact 20-char LCD Row 1 catch confirmation
    def _format_hook( self, channel, value ):
        return f'K{ channel :<2d} ==  { value :4.2f}  HOOK  '[ : 20 ]

    # _write_lcd_row1 - write 20-char feedback to patch screen Row 1
    def _write_lcd_row1( self, text ):
        disp = getattr( self.system, 'disp', None )
        if disp is not None :
            disp.write( 0, 1, text.ljust( 20 )[ : 20 ] )

    # _arm_locked - lock channels whose physical pot differs from target (caller holds _lock)
    def _arm_locked( self, targets ):
        self._targets = {}
        self._locked  = {}
        for ch, target in targets.items() :
            try :
                ch_i  = int( ch )
                tgt_f = max( 0.0, min( 1.0, float( target ) ) )
            except :
                continue
            if not ( 1 <= ch_i <= 16 ) :
                continue

            raw = self._read_hw( ch_i )
            self._prev[ ch_i ]    = raw
            self._targets[ ch_i ] = tgt_f
            self._locked[ ch_i ]  = abs( raw - tgt_f ) > self.TOLERANCE

    # arm - lock channels whose physical pot differs from preset target
    def arm( self, targets ):
        with self._lock :
            self._arm_locked( targets )

    # clear - unlock all channels (pass-through mode)
    def clear( self ):
        with self._lock :
            self._targets = {}
            self._locked  = {}

    # sync_async - schedule non-blocking RNBO parameter fetch and arm takeover
    def sync_async( self, delay = None, mute_during_sync = True, retry_delays = None ):
        if delay is None :
            delay = self.PRESET_SYNC_SEC

        with self._lock :
            if self._stopped :
                return
            if self._timer is not None :
                self._timer.cancel()
                self._timer = None
            self._sync_gen += 1
            gen = self._sync_gen
            if mute_during_sync :
                self._syncing = True

            t = Timer( max( 0.0, float( delay ) ), self._run_sync, args = ( gen, list( retry_delays or [] ) ) )
            t.daemon = True
            self._timer = t
            t.start()

    # schedule_boot_sync - arm takeover once boot ADC filter and RNBO settle
    def schedule_boot_sync( self ):
        self.sync_async(
            delay            = self.BOOT_SETTLE_SEC,
            mute_during_sync = False,
            retry_delays     = [ 1.5, 3.0 ],
        )

    # _run_sync - background worker to query RNBO OSCQuery and arm pickup
    def _run_sync( self, gen, remaining_retries ):
        targets = {}
        try :
            targets = self.system.rnbo.adc_targets()
        except :
            targets = {}

        with self._lock :
            if self._stopped or ( gen != self._sync_gen ) :
                return
            self._timer = None
            if targets :
                self._arm_locked( targets )
            self._syncing = False
            if ( not targets ) and remaining_retries :
                # rnbooscquery or patch may still be booting; retry without muting knobs
                next_delay = remaining_retries[ 0 ]
                rest       = remaining_retries[ 1 : ]
                t = Timer( float( next_delay ), self._run_sync, args = ( gen, rest ) )
                t.daemon = True
                self._timer = t
                t.start()

    # process - filter an ADC event; returns value to send or None if suppressed
    def process( self, channel, value ):
        now = monotonic()
        lcd_msg = None
        out_val = None

        with self._lock :
            # wait for initial ADC smoothing filter to settle at boot
            if now < self._boot_until :
                self._prev[ channel ] = value
                return None

            # hold sends briefly while preset/patch is loading asynchronously
            if self._syncing :
                self._prev[ channel ] = value
                return None

            # unlocked or unassigned channel passes straight through
            if not self._locked.get( channel, False ) :
                self._prev[ channel ] = value
                return value

            target = self._targets[ channel ]
            prev   = self._prev.get( channel, value )
            self._prev[ channel ] = value

            # catch on crossing (handles fast turns) or within tolerance window
            crossed = ( ( prev - target ) * ( value - target ) ) <= 0.0
            close   = abs( value - target ) <= self.TOLERANCE

            if crossed or close :
                self._locked[ channel ] = False
                lcd_msg = self._format_hook( channel, value )
                out_val = value
            else :
                lcd_msg = self._format_pickup( channel, value, target )
                out_val = None

        # write LCD outside lock to avoid blocking ADC event thread on I2C
        if lcd_msg is not None :
            self._write_lcd_row1( lcd_msg )

        return out_val

    # stop - cancel any pending sync timer cleanly
    def stop( self ):
        with self._lock :
            self._stopped = True
            self._syncing = False
            if self._timer is not None :
                self._timer.cancel()
                self._timer = None


#-------------------------------------------------------------------------------
# eof
#-------------------------------------------------------------------------------
