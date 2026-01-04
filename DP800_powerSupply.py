"""
RIGOL-DP832
Constant Voltage Measurement Script

This Python script is designed to interface with a DP800 series power supply via the PyVISA 
library to constantly monitor voltage and current. The user inputs a maximum voltage and current 
limit. The script sets these quantities; measures the change in voltage and current; and logs 
the results in a CSV file for further analysis.

Requirements:

- Python 3.x 
- PyVISA library for communication with VISA-compliant instruments
- NI-VISA drivers installed on your system
- USB Test and Measurement Device (IVI) driver installed on your system
- A DP832 series instrument connected via USB or GPIB
"""
import pyvisa
import time
import os
import sys
import csv
import instrumentCheck
from datetime import datetime
import plot_utils # Added for plotting

# Input Parameters
voltage_lim = [30, 30, 5]  # Voltage Limits for the 3 channels

# VISA address for the connected instrument
LOG_DIR = "Data"  # Folder to store CSV logs
DWELL_TIME = .5  # Dwell time in seconds (time to wait between settings)

# Exit out of the program is current progarm is run individualy
def mainExit(err):
    if __name__ == "__main__":
        print(err)
        exit(1)

# Set parameters to the device
def set_qty(inst, channel_num, param, value):
    inst.write(f":OUTP CH{channel_num}, ON")
    inst.write(f":SOUR{channel_num}:{param} {value}")

# Initialize csv file for logging data
def fileInit(testname):
    # Current timestamp for file naming
    timestamp = datetime.now().strftime('%d-%m-%y-%H-%M-%S')

    # Construct the filename for CSV data logging
    filename = os.path.join(LOG_DIR, f"{testname}_PSU_DP832_{timestamp}.csv")

    # Open the CSV file for logging the data (write mode)
    with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:
        csv_writer = csv.writer(csv_file)
        csv_writer.writerow(["Time", "Channel", "Voltage Limit (V)", "Current Limit (A)", "Measured Voltage (V)", "Measured Current (A)"])

    return filename

# Get measurements from device and log to csv file
def getMeasures(inst, filename):

    # Get list of channel that are turned on
    # channelsON = [chan for chan in range (1,4) if inst.query(f":OUTP? CH{str(chan)}").strip() == "ON"]
    channelsON = []

    for chan in range(1,4):
        time.sleep(0.1)
        if inst.query(f":OUTP? CH{str(chan)}").strip() == "ON":
            channelsON.append(chan)

    # All channel measurements
    chanOutput = []

    # Exit out of function if no channels are on
    if not channelsON: return []

    time.sleep(DWELL_TIME)

    # Open the csv file in append mode
    with open(filename, mode="a", newline="", encoding="utf-8") as csv_file:
        csv_writer = csv.writer(csv_file)

        for channel in channelsON:

            # Get measured voltage and current for the channel
            measured_voltage = float(inst.query(f":MEAS:VOLT? CH{channel}"))
            measured_current = float(inst.query(f":MEAS:CURR? CH{channel}"))

            # Get set voltage and current setting for the channel
            max_voltage = float(inst.query(f":SOUR{channel}:VOLT?"))
            max_current = float(inst.query(f":SOUR{channel}:CURR?"))

            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            csv_writer.writerow([current_time, channel, max_voltage, max_current, measured_voltage, measured_current])

            chanOutput.append((channel, current_time, measured_voltage, measured_current))
        
        return chanOutput
        

def terminate_conn(inst, filename):
    inst.write("*RST")
    print(f"Test complete. Data logged in {filename}")

def main():
    global inst
    
    os.makedirs(LOG_DIR, exist_ok=True)  # create the storing directory

    # Initialize VISA Resource Manager for instrument communication
    rm = pyvisa.ResourceManager()

    # Check if instrument is in given when run via main.py
    try:
        inst_address = sys.argv[1]
    except IndexError:
        # Get list of connected devices and their address
        connected_devices, all_addresses = instrumentCheck.find_visa_device()

        # Get VISA address for the connected instrument
        if "DP832" in connected_devices:
            inst_address = all_addresses[connected_devices.index("DP832")]
        else:
            # Print Error if device connection was not found
            mainExit("Error: Device Not Found\n")

    # Open the instrument connection using the VISA address
    try:
        inst = rm.open_resource(inst_address)
        print(f"Connected to: {inst.query('*IDN?').strip()}")  # Print the instrument's identity (IDN query)

        inst.write('*CLS') # Clears all the event registers.
        inst.write('*RST') # Reset device to deafult settings

    except pyvisa.errors.VisaIOError as e:
        # Display if Device is not connected
        if e.abbreviation == "VI_ERROR_RSRC_NFOUND":
            mainExit("\nError: Device Not Found")
            
        else: mainExit(f"Error: {e}")

    except Exception as e:
            # Print any errors encountered during the measurement process
            mainExit(f"Error: {e}")

    # Get the user's input for the test name
    testname = input("Enter Testname: ")

    # Get valid channel number
    while True:
        try:
            channel_num = int(input("Enter The Channel Number (1-3): "))
            if channel_num < 1 or channel_num > 3:
                print("Channel Number should be between 1-3\n")
            else:
                break
        except Exception as e:
            print(f"Error: {e}")

    # Get valid maximum voltage limit input
    while True:
        try:
            max_voltage = float(input(f"Enter Maximum Volage (V): (0V - {voltage_lim[channel_num - 1]}V): "))
            if max_voltage <= 0 or max_voltage > voltage_lim[channel_num - 1]:
                print(f"Voltage should be between 0V - {voltage_lim[channel_num - 1]}V\n")
            else:
                break
        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

    # Get valid max current limit input
    while True:
        try:
            max_current = float(input("Enter Maximum Current Limit (0A - 3A): "))
            if max_current <= 0 or max_current > 3:
                print("Max Current should be between 0A - 3A\n")
            else:
                break
        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

    # Initialize csv file for logging data from device
    filename = fileInit(testname)

    # Set Voltage and Current to channel
    set_qty(inst, channel_num, "VOLT", max_voltage)
    set_qty(inst, channel_num, "CURR", max_current)

    try:
        print("\nEnter Ctlr + c to stop loop.\n")
        try:
            log_duration = float(input("Log Data Duration (sec): "))
        except Exception as e:
            print(f"Error: {e}")

        start_time = time.time() # Start time for logging data

        while time.time() - start_time < log_duration:
            # Get all measurements data from device
            deviceData = getMeasures(inst, filename)

            if not deviceData: print("All Channels are turned off")
            
            for chanData in deviceData:
                channel, current_time, measured_voltage, measured_current = chanData
                
                print(f"Time: {current_time} | Channel: {channel} | Max Voltage: {max_voltage}V | " \
                    f"Max Current: {max_current}A | Voltage: {measured_voltage}V | Current: {measured_current}A")

    except KeyboardInterrupt:
        print("\nData Collection Stopped.")

    except Exception as e:
        print(f"Error: {e}")

    finally:
        # Terminate connection to device
        terminate_conn(inst, filename)
        inst.close()
        # Generate plot from CSV data
        plot_utils.generate_plot_from_csv(filename, testname, x_col="Time", y_cols=["Measured Voltage (V)", "Measured Current (A)"]) # Added plotting call


if __name__ == "__main__":
    main()
