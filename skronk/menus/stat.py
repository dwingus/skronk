#-------------------------------------------------------------------------------
# stat.py
#
# Skronk Menu Page For System Status
# Display cpu percent, mem percent, cpu temperature
#
# Cooper Baker (c) 2024
# http://nyquist.dev/skronk
#-------------------------------------------------------------------------------

#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from .page import page
from ..utility import cpu, mem, temp

#-------------------------------------------------------------------------------
# stat class
#-------------------------------------------------------------------------------
class stat( page ):

    # constructor
    def __init__( self, system ):
        super().__init__( system )

        self.cpu = cpu()

    # tick callback
    def tick( self ):
        self.draw()

    # draw page
    def draw( self ):
        self.clear()
        self.write( 0, 0, 'STAT                ' )
        self.write( 0, 1, '                    ' )
        self.write( 0, 2, f'cpu { self.cpu.stat() }% temp { temp() }c' )
        self.write( 0, 3, f'mem { mem() }%           ' )
        self.display()

    # sw1 - jump to RNBO patch menu
    def sw1( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.rnbo )

    # sw2 - disabled on STAT
    def sw2( self, value ):
        pass

    # sw3 - stay on STAT
    def sw3( self, value ):
        pass

    # sw4 - jump to NET page
    def sw4( self, value ):
        if value :
            self.system.menu.set_page( self.system.menu.net )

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
