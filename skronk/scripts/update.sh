#!/bin/bash
#-------------------------------------------------------------------------------
# update.sh
#
# Skronk Firmware Update Script (dwingus/skronk rnbo-custom)
#
# Cooper Baker (c) 2024
# http://nyquist.dev/skronk
#-------------------------------------------------------------------------------


#-------------------------------------------------------------------------------
# update skronk
#-------------------------------------------------------------------------------
echo ""
echo -e "\033[1mUpdating Skronk"
echo -e "\033[0m\033[1A"
echo ""


#-------------------------------------------------------------------------------
# sync with github
#-------------------------------------------------------------------------------
echo -e "\033[1mSyncing With Github..."
echo -e "\033[0m\033[1A"
echo ""
cd /home/pi/skronk
git pull
echo ""


#-------------------------------------------------------------------------------
# set permissions
#-------------------------------------------------------------------------------
echo -e "\033[1mSetting Permissions..."
echo -e "\033[0m\033[1A"
echo ""
cd /home/pi
chmod -v 755 ./skronk/skronk.py
chmod -v 700 ./skronk/skronk/scripts/update.sh
chmod -v 400 ./skronk/skronk/scripts/install.sh
chmod -v 400 ./skronk/skronk/scripts/upload.command
echo ""


#-------------------------------------------------------------------------------
# restart skronk service
#-------------------------------------------------------------------------------
echo -e "\033[1mRestarting Skronk Service..."
echo -e "\033[0m\033[1A"
echo ""
sudo systemctl restart skronk.service
sudo systemctl status skronk.service
echo ""


#-------------------------------------------------------------------------------
# update complete
#-------------------------------------------------------------------------------
echo -e "\033[1mUpdate Complete"
echo -e "\033[0m\033[1A"
echo ""


#-------------------------------------------------------------------------------
# eof
#-------------------------------------------------------------------------------
