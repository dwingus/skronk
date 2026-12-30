#-------------------------------------------------------------------------------
# rec.py
#
# Skronk Menu Page For Audio Recording (via jack_capture)
# SW1: RNBO | SW2: Start/Stop | SW3: STAT | SW4: NET | SW5: REC | SW6-8: disabled
#
# Clay Chaplin (c) 2026
#-------------------------------------------------------------------------------
# pylint: disable = bare-except
#-------------------------------------------------------------------------------


#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from os         import environ, geteuid, makedirs, chown, path
from pwd        import getpwnam
from grp        import getgrnam
from re         import sub
from shutil     import disk_usage, which
from signal     import SIGINT
from subprocess import Popen, DEVNULL, PIPE, TimeoutExpired
from threading  import Lock
from time       import monotonic, sleep, strftime
from .page      import page


#-------------------------------------------------------------------------------
# rec class
#-------------------------------------------------------------------------------
class rec( page ):

    # recording configuration
    REC_DIR      = '/home/pi/Documents/rnbo/datafiles'
    REC_USER     = 'pi'
    REC_GROUP    = 'audio'
    REC_BITS     = '24'
    REC_CHANNELS = '2'
    REC_FORMAT   = 'wav'

    # constructor
    def __init__( self, system ):
        super().__init__( system )

        self._lock           = Lock()
        self.proc            = None
        self.start_time      = None
        self.current_path    = ''
        self.last_saved      = ''
        self.status_msg      = ''

        # cached free space so 10Hz tick does not hammer disk
        self._cached_free_gb = 0
        self._last_info_ts   = 0.0
        self._last_draw_key  = None

    # is_recording - return True if jack_capture subprocess is active
    def is_recording( self ):
        return ( self.proc is not None ) and ( self.proc.poll() is None )

    # poll - called periodically even when menu is closed to detect unexpected exit
    def poll( self ):
        stopped_unexpectedly = False
        with self._lock :
            if ( self.proc is not None ) and ( self.proc.poll() is not None ) :
                rc = self.proc.returncode
                self._close_proc_pipes()
                self.proc       = None
                self.start_time = None
                if rc == 0 and self.current_path and path.exists( self.current_path ) and path.getsize( self.current_path ) > 0 :
                    self.last_saved = self._format_saved( self.current_path )
                    self.status_msg = ''
                else :
                    self.status_msg = 'ERR: rec stopped'
                self.current_path    = ''
                stopped_unexpectedly = True
        if stopped_unexpectedly :
            if self.system.disp :
                self.system.disp.set_rec_indicator( False )
            if self.system.menu and self.system.menu.visible and ( self.system.menu.page is self ) :
                self._last_draw_key = None
                self.draw()

    # _close_proc_pipes - release subprocess stderr pipe safely
    def _close_proc_pipes( self ):
        try :
            if self.proc and self.proc.stderr :
                self.proc.stderr.close()
        except :
            pass

    # _format_saved - format compact saved summary without seconds
    def _format_saved( self, filepath ):
        size     = path.getsize( filepath )
        mb       = size / ( 1024.0 * 1024.0 )
        size_str = f'{ mb :.1f}MB' if mb >= 0.1 else f'{ max( 1, size // 1024 ) }KB'
        return f'Saved { size_str } { strftime( "%H:%M" ) }'

    # _refresh_info - refresh free disk space (throttled)
    def _refresh_info( self, force = False ):
        now = monotonic()
        if ( not force ) and ( ( now - self._last_info_ts ) < 2.0 ) :
            return
        self._last_info_ts = now
        try :
            target = self.REC_DIR if path.isdir( self.REC_DIR ) else '/'
            self._cached_free_gb = int( disk_usage( target ).free // ( 1024 ** 3 ) )
        except :
            self._cached_free_gb = 0

    # _sanitize_name - clean patch name for safe WAV filenames
    def _sanitize_name( self, raw ):
        cleaned = sub( r'[^A-Za-z0-9_-]+', '_', ( raw or '' ).strip() ).strip( '_' )
        return cleaned[ : 32 ] if cleaned else 'rec'

    # _ensure_rec_dir - create datafiles directory with pi:audio ownership if needed
    def _ensure_rec_dir( self ):
        if path.isdir( self.REC_DIR ) :
            return
        makedirs( self.REC_DIR, exist_ok = True )
        if geteuid() == 0 :
            try :
                uid = getpwnam( self.REC_USER ).pw_uid
                gid = getgrnam( self.REC_GROUP ).gr_gid
                chown( self.REC_DIR, uid, gid )
            except :
                pass

    # start_recording - launch jack_capture as pi:audio writing to RNBO datafiles
    def start_recording( self ):
        with self._lock :
            if self.is_recording() :
                return True

            if not which( 'jack_capture' ) :
                self.status_msg = 'ERR: no jack_capture'
                return False

            try :
                self._ensure_rec_dir()
            except :
                self.status_msg = 'ERR: cant mkdir rec'
                return False

            try :
                patch = self.system.rnbo.current_patch() or ''
            except :
                patch = ''
            prefix   = self._sanitize_name( patch )
            stamp    = strftime( '%Y%m%d_%H%M%S' )
            filename = f'{ prefix }_{ stamp }.{ self.REC_FORMAT }'
            filepath = path.join( self.REC_DIR, filename )

            cmd = [
                'jack_capture',
                '-b', self.REC_BITS,
                '-c', self.REC_CHANNELS,
                '-f', self.REC_FORMAT,
                '--daemon',
                filepath,
            ]

            kwargs = {
                'stdin'  : DEVNULL,
                'stdout' : DEVNULL,
                'stderr' : PIPE,
            }

            # skronk.service runs as root, while rnbooscquery/JACK runs as pi
            if geteuid() == 0 :
                try :
                    pw  = getpwnam( self.REC_USER )
                    env = environ.copy()
                    env[ 'HOME' ]            = pw.pw_dir
                    env[ 'USER' ]            = self.REC_USER
                    env[ 'LOGNAME' ]         = self.REC_USER
                    env[ 'XDG_RUNTIME_DIR' ] = f'/run/user/{ pw.pw_uid }'
                    kwargs[ 'user' ]         = self.REC_USER
                    kwargs[ 'env' ]          = env
                    try :
                        getgrnam( self.REC_GROUP )
                        kwargs[ 'group' ]        = self.REC_GROUP
                        kwargs[ 'extra_groups' ] = [ self.REC_GROUP ]
                    except :
                        pass
                except :
                    pass

            try :
                self.proc = Popen( cmd, **kwargs )
            except :
                self.proc       = None
                self.status_msg = 'ERR: launch failed'
                return False

            # brief check to catch immediate startup failures (e.g. JACK offline)
            sleep( 0.15 )
            if self.proc.poll() is not None :
                err_txt = ''
                try :
                    if self.proc.stderr :
                        err_txt = self.proc.stderr.read().decode( 'utf-8', 'ignore' ).strip()
                except :
                    pass
                print( f'[rec] jack_capture exited early (rc={ self.proc.returncode }): { err_txt }' )
                self._close_proc_pipes()
                self.proc       = None
                self.start_time = None
                self.status_msg = 'ERR: JACK not ready'
                return False

            self.current_path = filepath
            self.start_time   = monotonic()
            self.status_msg   = ''

        if self.system.disp :
            self.system.disp.set_rec_indicator( True )
        self._last_draw_key = None
        return True

    # stop_recording - cleanly finalize WAV via SIGINT
    def stop_recording( self ):
        saved_name = ''
        with self._lock :
            if self.proc is None :
                if self.system.disp :
                    self.system.disp.set_rec_indicator( False )
                return ''

            proc = self.proc
            if proc.poll() is None :
                try :
                    proc.send_signal( SIGINT )
                    proc.wait( timeout = 5.0 )
                except TimeoutExpired :
                    try :
                        proc.terminate()
                        proc.wait( timeout = 2.0 )
                    except :
                        try :
                            proc.kill()
                            proc.wait( timeout = 1.0 )
                        except :
                            pass
                except :
                    pass

            self._close_proc_pipes()
            self.proc       = None
            self.start_time = None

            if self.current_path and path.exists( self.current_path ) and path.getsize( self.current_path ) > 0 :
                saved_name      = path.basename( self.current_path )
                self.last_saved = self._format_saved( self.current_path )
                self.status_msg = ''
            else :
                self.status_msg = 'ERR: empty rec file'

            self.current_path = ''

        if self.system.disp :
            self.system.disp.set_rec_indicator( False )
        self._last_draw_key = None
        return saved_name

    # _format_timer - format elapsed duration string
    def _format_timer( self, secs ):
        secs = max( 0, int( secs ) )
        h    = secs // 3600
        m    = ( secs % 3600 ) // 60
        s    = secs % 60
        if h > 0 :
            return f'{ h }:{ m :02d}:{ s :02d}'
        return f'{ m :02d}:{ s :02d}'

    # tick - update live recording timer/blink while REC page is visible
    def tick( self ):
        if self.is_recording() :
            now      = monotonic()
            elapsed  = int( now - ( self.start_time or now ) )
            blink_on = ( int( now / 0.8 ) % 2 ) == 0
            key      = ( True, elapsed, blink_on )
            if key != self._last_draw_key :
                self._last_draw_key = key
                self.draw()
        else :
            self._refresh_info()
            key = ( False, self._cached_free_gb, self.last_saved, self.status_msg )
            if key != self._last_draw_key :
                self._last_draw_key = key
                self.draw()

    # draw - render minimal 20x4 REC menu screen
    def draw( self ):
        if self.is_recording() :
            now      = monotonic()
            elapsed  = int( now - ( self.start_time or now ) )
            blink_on = ( int( now / 0.8 ) % 2 ) == 0
            dot      = self.system.disp.REC_DOT if ( blink_on and self.system.disp ) else ' '
            timer    = self._format_timer( elapsed )

            self.write( 0, 0, f'REC { dot }{ timer :>15}'[ : 20 ] )
            self.write( 0, 1, '\xff\xff STOP \xff\xff'.center( 20 ) )
            self.write( 0, 2, ' ' * 20 )
            self.write( 0, 3, ' ' * 20 )
        else :
            self._refresh_info()
            free_str = f'{ self._cached_free_gb }GB'

            self.write( 0, 0, f'REC{ free_str :>17}'[ : 20 ] )
            self.write( 0, 1, '\xff\xff START \xff\xff'.center( 20 ) )
            self.write( 0, 2, ' ' * 20 )
            if self.status_msg :
                self.write( 0, 3, self.status_msg[ : 20 ].ljust( 20 ) )
            elif self.last_saved :
                self.write( 0, 3, self.last_saved[ : 20 ].ljust( 20 ) )
            else :
                self.write( 0, 3, ' ' * 20 )

        self.display()

    # sw1 - jump to RNBO patch menu
    def sw1( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.rnbo )

    # sw2 - start recording (and exit menu) or stop recording
    def sw2( self, value ):
        if value :
            if self.is_recording() :
                self.stop_recording()
                self._refresh_info( force = True )
                self.draw()
            else :
                if self.start_recording() :
                    self.system.menu.toggle()
                else :
                    self.draw()

    # sw3 - jump to STAT page
    def sw3( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.stat )

    # sw4 - jump to NET page
    def sw4( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.net )

    # sw5 - stay on REC page
    def sw5( self, value ):
        pass

    # sw6-8 - disabled
    def sw6( self, value ):
        pass

    def sw7( self, value ):
        pass

    def sw8( self, value ):
        pass


#-------------------------------------------------------------------------------
# eof
#-------------------------------------------------------------------------------
