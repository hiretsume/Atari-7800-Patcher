# Atari-7800-Patcher
Patch the Atari 7800+ to play games off a flash drive.
This console has retroarch built in and that is being used to emulate the carts. What this does is it creates a menu to allow you to load backups from a flash drive and also load cartridges.

Required: 
A USB-C otg cable with power delivery, or y-cable for example
Flash drive formatted to fat32
Windows PC to flash the firmware
Your own games.

Features:
Original carts work!
Controllers work. Original joystick, original paddles, and CX78+ works!
Boxart!

To install:
1. Download the official firmware installer either from Atari age or the Atari site.
2. Extract the .exe you downloaded.
3. Install Python 3 (3.9 is available in the windows store.
4. Copy the python script to the extracted folder.
5. Open terminal or cmd in the folder where the firmware and script are
6. Run "python3 patch_atari_usb_menu.py Atari_Firmware.img patched.img"
7. Delete "Atari_Firmware.img" and rename "patched.img" to "Atari_Firmware.img"
8. Run the updater exe in the folder and update the console like normal
9. Setup your usb and plug it all in.

How it works:
When booting the console with a game and flash drive connected you are brought to a menu. You can either choose a game on the flash drive or select load cartridge. 
When booting without a usb and have a cartridge inserted, then it will default to the cartridge.
When booting without a flash drive and without a cartridge you are brought to the "no game detected" screen. The options menu comes up when pressing Select-Reset"
If you want to exit and go back to the rom selection screen hold "Select+Reset" for 3 seconds and the console will reset. 
Directories can go up to 5 levels deep.
For boxart the images need to be in the rom directory/images. .jpg and .png are supported. Needs to be the same name as the rom. So if you want box art for rom usb://2600/berzerk.a26, the berserk.jpg needs to go in usb://2600/images/. 
Paddles work, but you have to press fire to establish player 1. 

*Claude was used to help create this script. I tested over 30 different firmware revisions and settled on this one. 
