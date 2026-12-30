#-------------------------------------------------------------------------------
# rnbo.py
#
# Skronk Menu Page For RNBO
# Top-anchored 4-row wheel-picker patch selector
# SW1: scroll | SW2: load | SW3: STAT | SW4: NET | SW5: REC | SW6-8: disabled
#
# Cooper Baker (c) 2024
# http://nyquist.dev
#-------------------------------------------------------------------------------

#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from .page import page

#-------------------------------------------------------------------------------
# rnbo class
#-------------------------------------------------------------------------------
class rnbo( page ):
    def __init__( self, system ):
        super().__init__( system )

        # wheel selection index and sync flag
        self.index  = 0
        self.synced = False

    # get_patches - return non-empty patch names
    def get_patches( self ):
        self.system.rnbo.ls()
        return [ p for p in self.system.rnbo.patch if p ]

    # snap_to_active - set wheel to currently loaded patch
    def snap_to_active( self, patches ):
        active = self.system.rnbo.current_patch()
        if active and active in patches :
            self.index = patches.index( active )
        elif patches :
            self.index = self.index % len( patches )
        else :
            self.index = 0

    # draw page - top-row active selection + 3 upcoming wheel rows
    def draw( self ):
        patches = self.get_patches()
        count   = len( patches )

        # snap to currently loaded patch when menu first opens
        if not self.synced :
            self.snap_to_active( patches )
            self.synced = True

        if count == 0 :
            self.write( 0, 0, 'NO PATCHES'.center( 20 ) )
            self.write( 0, 1, ' ' * 20 )
            self.write( 0, 2, ' ' * 20 )
            self.write( 0, 3, ' ' * 20 )
        else :
            self.index = self.index % count

            # row 0: selected patch in ALL CAPS with solid block framing
            curr_name = patches[ self.index ][ : 14 ].upper()
            self.write( 0, 0, f'\xff\xff {curr_name.center( 14 )} \xff\xff' )

            # rows 1-3: next 3 upcoming patches in the wheel
            for row in range( 1, 4 ):
                if count > row :
                    item_name = patches[ ( self.index + row ) % count ][ : 16 ]
                    self.write( 0, row, item_name.center( 20 ) )
                else :
                    self.write( 0, row, ' ' * 20 )

        self.display()

    # sw1 - roll wheel bottom-up (advance selection upward)
    def sw1( self, value ):
        if value :
            patches = self.get_patches()
            if patches :
                self.index = ( self.index + 1 ) % len( patches )
                self.draw()

    # sw2 - load selected patch and exit menu
    def sw2( self, value ):
        if value :
            patches = self.get_patches()
            if patches :
                self.system.rnbo.load( patches[ self.index ] )
                self.synced = False
                self.system.menu.toggle()

    # sw3 - jump to STAT page
    def sw3( self, value ):
        if value :
            self.synced = False
            self.system.menu.set_page( self.system.menu.stat )

    # sw4 - jump to NET page
    def sw4( self, value ):
        if value :
            self.synced = False
            self.system.menu.set_page( self.system.menu.net )

    # sw5 - jump to REC page
    def sw5( self, value ):
        if value :
            self.synced = False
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
