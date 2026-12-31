#-------------------------------------------------------------------------------
# rainbow.py
#
# Skronk RNBO Interface Object
#
# Cooper Baker (c) 2024
# http://nyquist.dev
#-------------------------------------------------------------------------------
# pylint: disable = bare-except
#-------------------------------------------------------------------------------


#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from re             import match, search
from time           import sleep
from urllib.request import urlopen
from json           import loads


#-------------------------------------------------------------------------------
# rainbow class
#-------------------------------------------------------------------------------
class rainbow():

    # constructor
    def __init__( self, skronk ):

        self.system = skronk
        self.osc    = skronk.osc

        # local rnbo @ http://127.0.0.1:5678
        self.ip = '127.0.0.1'
        self.port = 5678
        self.url = 'http://' + self.ip + ':' + str( self.port )

        # patches and presets
        self.patch   = []
        self.patches = 0
        self.online  = False

        # tell rnbo skronk is listening so rnbo will send osc messages
        self.register_listener()

    # register_listener - subscribe skronk to rnbo osc broadcasts
    def register_listener( self ):
        self.osc.send( '/rnbo/listeners/add', self.osc.in_ip + ':' + str( self.osc.in_port ) )

    # disable_auto_start - prevent rnbooscquery from reloading the last patch on boot
    def disable_auto_start( self ):
        self.osc.send( '/rnbo/config/auto_start_last', False )

    # boot_silent - disable auto-start and unload any auto-loaded boot patch
    def boot_silent( self ):
        self.register_listener()
        self.disable_auto_start()
        if self.current_patch() != '' :
            self.stop()

    # command - command handler
    def command( self, *args ):
        if args[ 0 ] == 'preset' :   # preset name     ~ load preset "name"
            self.preset( str( args[ 1 ] ) )

    # osc_format - turn rnbo @meta {'osc':'/messages'} into normal osc messages
    def osc_format( self, address, *args ):
        rnbo_meta = address.split( ' ' )
        if len( rnbo_meta ) > 1 :
            address = rnbo_meta[ 0 ]
            if args :
                args = rnbo_meta[ 1 : ] + [ args[ 0 ] ]
            else :
                args = rnbo_meta[ 1 : ]
        return address, *args

    # ls - fill self.patch[] with names of available patches
    def ls( self ):
        self.patches = 0
        self.patch   = []
        try :
            json = loads( urlopen( self.url + '/rnbo/patchers', timeout = 1.0 ).read() )
            self.online = True
            for name in json[ 'CONTENTS' ]:
                self.patch.append( name )
            self.patch.sort( key = lambda x:x[ 0 ] )
            while len( self.patch ) < 4 :
                self.patch.append( '' )
            self.patches = len( self.patch )
        except :
            self.online  = False
            self.patch   = []
            self.patches = 0

    # current_patch - return current patch name string
    def current_patch( self ):
        try :
            json = loads( urlopen( self.url + '/rnbo/inst/0/name', timeout = 1.0 ).read() )
            return json[ 'VALUE' ]
        except:
            return ''

    # preset - load a preset by name
    def preset( self, name ) :
        self.osc.send( '/rnbo/inst/0/presets/load', name )
        if getattr( self.system, 'takeover', None ) :
            self.system.takeover.sync_async(
                delay        = self.system.takeover.PRESET_SYNC_SEC,
                retry_delays = [ 0.25 ],
            )

    # _unwrap_num - extract a float from scalar or 1-element OSCQuery VALUE list
    def _unwrap_num( self, val ):
        if isinstance( val, list ) and len( val ) == 1 :
            val = val[ 0 ]
        if isinstance( val, bool ) :
            return None
        if isinstance( val, ( int, float ) ) :
            return float( val )
        return None

    # _channel_from_meta - extract /adc/N channel index from RNBO @meta payload
    def _channel_from_meta( self, meta ):
        if not meta :
            return None
        if isinstance( meta, list ) and len( meta ) == 1 :
            meta = meta[ 0 ]
        if isinstance( meta, dict ) :
            osc_val = meta.get( 'osc' )
            if isinstance( osc_val, dict ) :
                osc_val = osc_val.get( 'addr' ) or osc_val.get( 'address' )
            if isinstance( osc_val, str ) :
                m = search( r'/adc/(\d+)(?:\b|$)', osc_val )
                if m :
                    return int( m.group( 1 ) )
            return None
        if isinstance( meta, str ) :
            try :
                parsed = loads( meta )
                if isinstance( parsed, dict ) :
                    return self._channel_from_meta( parsed )
            except :
                pass
            m = search( r'/adc/(\d+)(?:\b|$)', meta )
            if m :
                return int( m.group( 1 ) )
        return None

    # _extract_param_value - return 0..1 target value from an OSCQuery param node
    def _extract_param_value( self, node ):
        val      = self._unwrap_num( node.get( 'VALUE' ) )
        contents = node.get( 'CONTENTS' )
        norm     = None
        if isinstance( contents, dict ) and isinstance( contents.get( 'normalized' ), dict ) :
            norm = self._unwrap_num( contents[ 'normalized' ].get( 'VALUE' ) )

        if ( val is not None ) and ( 0.0 <= val <= 1.0 ) :
            return val
        if ( norm is not None ) and ( 0.0 <= norm <= 1.0 ) :
            return norm
        return val

    # _walk_params - recursively extract { adc_channel: value } from OSCQuery tree
    def _walk_params( self, contents, targets, meta_matched ):
        skip_keys = { 'normalized', 'meta', 'index', 'display_name' }
        for key, node in contents.items() :
            if ( key in skip_keys ) or ( not isinstance( node, dict ) ) :
                continue

            sub = node.get( 'CONTENTS' )
            meta_raw = node.get( 'META' )
            if ( not meta_raw ) and isinstance( sub, dict ) and isinstance( sub.get( 'meta' ), dict ) :
                meta_raw = sub[ 'meta' ].get( 'VALUE' )

            ch      = self._channel_from_meta( meta_raw )
            is_meta = ch is not None

            if ch is None :
                m = match( r'^adc(\d+)$', str( key ).lower() )
                if m :
                    ch = int( m.group( 1 ) )

            if ( ch is not None ) and ( 1 <= ch <= 16 ) :
                val = self._extract_param_value( node )
                if ( val is not None ) and ( is_meta or ( ch not in meta_matched ) ) :
                    targets[ ch ] = val
                    if is_meta :
                        meta_matched.add( ch )

            if isinstance( sub, dict ) :
                self._walk_params( sub, targets, meta_matched )

    # adc_targets - fetch current RNBO parameter values mapped to /adc/1..16
    def adc_targets( self ):
        targets = {}
        try :
            data     = loads( urlopen( self.url + '/rnbo/inst/0/params', timeout = 1.0 ).read() )
            contents = data.get( 'CONTENTS' ) if isinstance( data, dict ) else None
            if isinstance( contents, dict ) :
                self._walk_params( contents, targets, set() )
        except :
            return {}
        return targets

    # active - report state of rnbo/jack
    def active( self ):
        try :
            json = loads( urlopen( self.url + '/rnbo/jack/active', timeout = 1.0 ).read() )
            state = json[ 'TYPE' ]
        except :
            state = 'F'
        if state == 'T' :
            return 1
        return 0

    # load - cleanly unload existing patch, load new patch, and re-bind listener
    def load( self, patch ):
        if not patch :
            return
        if getattr( self.system, 'takeover', None ) :
            self.system.takeover.sync_async(
                delay        = 0.70,
                retry_delays = [ 0.50, 1.00 ],
            )
        if self.current_patch() != '' :
            self.stop()
            sleep( 0.25 )
        self.osc.send( '/rnbo/inst/control/load', [ 0, patch ] )
        sleep( 0.25 )
        self.register_listener()
        if getattr( self.system, 'takeover', None ) :
            self.system.takeover.sync_async(
                delay        = self.system.takeover.PATCH_SYNC_SEC,
                retry_delays = [ 0.40, 1.00 ],
            )

    # stop - unload a patch
    def stop( self ):
        self.osc.send( '/rnbo/inst/control/unload', 0 )
        if getattr( self.system, 'takeover', None ) :
            self.system.takeover.clear()

    # off - deactivate jack
    def off( self ):
        self.osc.send( '/rnbo/jack/active', 0 )


#-------------------------------------------------------------------------------
# sandbox
#-------------------------------------------------------------------------------
    # def on( self ):
    #     self.osc.send( '/rnbo/jack/active', 1 )

    # def device( self, name ):
        # osc.send( '/rnbo/jack/config/card', [ 's', name ] )
        # osc.send( '/rnbo/jack/active, 0' )
        # osc.send( '/rnbo/jack/active, 1' )

    # def get_devices( self ):
        # ?

#-------------------------------------------------------------------------------
# eof
#-------------------------------------------------------------------------------
