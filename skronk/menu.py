#-------------------------------------------------------------------------------
# menu.py
#
# Skronk Menu Object
#
# Cooper Baker (c) 2024
# http://nyquist.dev
#-------------------------------------------------------------------------------

#-------------------------------------------------------------------------------
# imports
#-------------------------------------------------------------------------------
from .thread     import thread
from .menus.net  import net
from .menus.rec  import rec
from .menus.rnbo import rnbo
from .menus.stat import stat

#-------------------------------------------------------------------------------
# menu class
#-------------------------------------------------------------------------------
class menu():

    # toggle switch for menu visibility
    MENU_SWITCH = 17

    # tick rate
    TICK_MSEC = 100

    # constructor
    def __init__( self, system ):

        # store the system object
        self.system = system

        # create pages
        self.net  = net ( system )
        self.stat = stat( system )
        self.rnbo = rnbo( system )
        self.rec  = rec ( system )

        # set up page navigation: nav( up, down, left, right )
        self.net.nav ( None, None, self.rnbo, self.stat )
        self.stat.nav( None, None, self.net,  self.rnbo )
        self.rnbo.nav( None, None, self.stat, self.net  )
        self.rec.nav ( None, None, self.net,  self.rnbo )

        # current active page (default to RNBO patch loader)
        self.page = self.rnbo

        # visible flag
        self.visible = 0

        # switches pressed while menu was open (suppress release bleed-through)
        self._suppressed = set()

        # page tick() thread
        self.tick_thread = thread( self.tick, self.TICK_MSEC )

    # tick - threaded callback to run visible page tick() method
    def tick( self ):
        self.rec.poll()
        if self.visible :
            self.page.tick()

    # stop - stop the tick thread and finalize any active recording
    def stop( self ):
        self.tick_thread.stop()
        self.rec.stop_recording()

    # sw_event - switch event callback handler (returns True if consumed by menu)
    def sw_event( self, channel, value ):
        if channel == self.MENU_SWITCH :
            if value :
                self.toggle()
            return True

        if self.visible :
            if value :
                self._suppressed.add( channel )
            else :
                self._suppressed.discard( channel )
            self.page.sw_event( channel, value )
            return True

        if ( not value ) and ( channel in self._suppressed ) :
            self._suppressed.discard( channel )
            return True

        return False

    # open - show menu directly on the specified page (default: RNBO)
    def open( self, page = None ):
        self.page = page if page else self.rnbo
        self.page.draw()
        self.system.disp.set_buffer( self.page.buffer )
        self.visible = 1

    # toggle - activate / deactivate the page
    def toggle( self ):
        # grip it and flip it
        self.visible = not( self.visible )
        if self.visible :
            self.page = self.rec if self.rec.is_recording() else self.rnbo
            self.page.tick()
            self.page.draw()
            self.system.disp.set_buffer( self.page.buffer )
        else :
            self.system.disp.set_buffer( self.system.disp.buffer )

    # set_page - set the active page
    def set_page( self, page ):
        if page :
            self.page = page
            if self.visible :
                self.page.tick()
                self.page.draw()
                self.system.disp.set_buffer( self.page.buffer )

#-------------------------------------------------------------------------------
# eof
#-------------------------------------------------------------------------------
