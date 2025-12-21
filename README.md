"""
This script serves as the entry point of the automation framework. 
It finds all available devices and allows the user to select which instruments/scripts to run. 
Alternatively, allows the user to create or to run saved test cases and log the computed results.
"""

import subprocess
import instrumentCheck
import readTestCases

# All valid devices along with their name and python script path
device_data = {    
    'DP832': {'name': "Power Supply (RIGOL-DP832)", 'script': "DP800_powerSupply.py"},
    'GDM8261A': {'name': "Digital Multimeter (GWINSTEK-GDM8261A)", 'script': "multimeter.py"},
    'DL3021A': {'name': "Electronic Load (RIGOL-DL3000)", 'script': "electronicLoad.py"},
    'MSO5354': {'name': "Digital Oscilloscope (RIGOL-MSO5354)", 'script': "oscilloscope.py"},
    'EDU-X 1002A': {'name': "Digital Oscilloscope (Keysight EDU-X 1002A)", 'script': "oscilloscope.py"},
    'SVA1032X': {'name': "Spectrum Analyzer (Siglent SVA1032X)", 'script': "spectrumAnalyser.py"},
    'PLR3610' : {'name': "Power Supply (GWInstek PLR-3610)", 'script': "PLR3610_powerSupply.py"},
    'count': 0
}

def test_device(connected_devices, inst_address):
    # Get valid device number to test
    while True:
        try:
            # Display Available Devices to Test
            print("\nAvailable Instruments to Test:")

            device_data['count'] = 0 # Reset device count

            # Loop through connected devices
            for device in connected_devices:
                if device in device_data: # Print Device name if it is a valid testing device
                    device_data['count'] += 1 # Increment device count by 1

                    # print the available devices and store their respective number in the dictionary
                    print(f"{device_data['count']}. {device_data[device]['name']}")

            device_data['count'] += 1 # Increment for Read XLSX
            print(f"{device_data['count']}. Run Saved XLSX Test Cases")

            # Increment for exit count (Last option)
            device_data['count'] += 1
            exit_count = device_data['count']

            print(f"{exit_count}. Exit") # Display option to exit program

            # Get user chosen device to test
            device_num = int(input(f"Enter the device number to select (1-{exit_count}): "))

            # Check if device input is with valid range
            if device_num < 1 or device_num > exit_count:
                print("Invalid Device Number.\n")
                continue # Continue to next loop cycle if invalid input

            if device_num == exit_count: 
                break   # Exit out of the program if exit option is chosen
            elif device_num == exit_count - 1:
                # Run readTestCases for saved test case sequences
                readTestCases.getFiles(connected_devices, inst_address)
                continue

            # Get corresponding device name from number
            device_name = connected_devices[device_num - 1]

            # Run python script for the selected device
            try:
                subprocess.run(['python', device_data[device_name]['script'], inst_address[device_num-1]])
            except KeyboardInterrupt:
                pass # Continue on if logging interrupted by user

            except Exception as e:
                # Print any errors encountered during the measurement process
                print(f"Error: {e}")
            
        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

def main():
    # Get list of connected devices and their address
    connected_devices, inst_address = instrumentCheck.find_visa_device()

    # Test Devices if any are connected
    if(connected_devices):
        test_device(connected_devices, inst_address)

if __name__ == '__main__':
    main()
# RIGOL-instrument-Automation
