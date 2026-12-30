#-------------------------------------------------------------------------------
# net.py
#
# Skronk Menu Page For Network Info
# Display wifi ip, mac, connected ssid
#
# Cooper Baker (c) 2024
# http://nyquist.dev/skronk
#-------------------------------------------------------------------------------

#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from .page import page
from ..utility import hostname, ip, mac, ssid

#-------------------------------------------------------------------------------
# net class
#-------------------------------------------------------------------------------
class net( page ):

    # constructor
    def __init__( self, system ):
        super().__init__( system )

    # draw page
    def draw( self ):
        self.clear()
        hostname_ssid = ( hostname() + ' @ ' + ssid() )[ : 20 ]
        self.write( 0, 0, 'NET                 ' )
        self.write( 0, 1, ip( 'wlan0' ).strip().ljust( 20 ) )
        self.write( 0, 2, f'{hostname_ssid:20s}' )
        self.write( 0, 3, mac( 'wlan0' ).strip().ljust( 20 ) )
        self.display()

    # sw1 - jump to RNBO patch menu
    def sw1( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.rnbo )

    # sw2 - disabled on NET
    def sw2( self, value ):
        pass

    # sw3 - jump to STAT page
    def sw3( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.stat )

    # sw4 - stay on NET
    def sw4( self, value ):
        pass

    # sw5 - jump to REC page
    def sw5( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.rec )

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
