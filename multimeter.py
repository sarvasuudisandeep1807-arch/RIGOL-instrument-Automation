"""
GWINSTEK-GDM8261A
Digital Measurement Multimeter

This Python script interfaces with a GWinstek GDM8261A digital measurement multimeter using the 
PyVISA library to automate data acquisition from over a USB connection. It allows the user to 
configure primary and secondary measurement quantities (e.g., voltage, current, resistance),
define data resolution and range, and log measurement data to a CSV file for further analysis.

Requirements:
- Python 3.x
- NI-VISA drivers installed on your system
- USB Test and Measurement Device (IVI) driver installed on your system
- A GWinstek GDM8261A instrument connected via USB or GPIB
"""
import pyvisa
import time
import sys
import os
import csv
import instrumentCheck
from datetime import datetime
import plot_utils # Added for plotting [cite: 1]

# === User Config ===
DWELL_TIME = .5  # Dwell time in seconds (time to wait between settings)
LOG_DIR = "Data"  # Folder to store CSV logs
MEASUREMENT_COMMAND = 'READ?'  # Command to read the measurement data

# === Initialization === 
measures_lst = ["VOLT", "CURR", "RES", "FREQ", "PER", "TEMP", "NON"]
measures_desp = ['Voltage (V)', 'Current (A)', 'Resistance (Ω)', 'Frequency (Hz)', 
                 'Period (s)', 'Temperature (°C)', "None"]

# Exit out of the program is current progarm is run individualy
def mainExit(err):
    if __name__ == "__main__":
        print(err)
        exit(1)

def set_config(inst, screen, measure, params):
    time.sleep(DWELL_TIME)
    inst.write(f'CONF{screen}:{measure} {params}')
    time.sleep(DWELL_TIME)

def fileInit(inst, testname):
    timestamp = datetime.now().strftime('%d-%m-%y-%H-%M-%S')  # Current timestamp for file naming

    # Construct the filename for CSV data logging, including the test name and timestamp
    csv_filename = os.path.join(LOG_DIR, f"{testname}_DMM_GDM8261a_{timestamp}.csv")

    # === CSV Log File Setup === 
    try:
        csv_file = open(csv_filename, mode='w', newline='',  encoding="utf-8")
        csv_writer = csv.writer(csv_file)
    except Exception as e:
        inst.close()
        mainExit(f"Failed to open CSV log file: {e}")

    # Write CSV header names to label the columns
    csv_writer.writerow(["Timestamp", "Screen 1", "Value 1", "Screen 2", "Value 2"]) # Write csv header names to the file

    csv_file.close() # Close csv file
    
    return csv_filename

# Fetch and log data from the device to a csv file
def fetch_data(inst, filename):
    time.sleep(DWELL_TIME) # Time to stabalize device

    try:
        # Get measurement value from device
        inst.write(MEASUREMENT_COMMAND)
        reading = inst.read().strip().split(",") #split the reading per screen
    except pyvisa.errors.VisaIOError as e:
        reading = ["N/A"]

    except Exception as e:
        print("Electronic Load encountered an Error:", e)

    # Store N/A if second screen is disabled
    if len(reading) == 1: reading.append("N/A")

    # Get current timestamp to display and store data
    timestamp_now = datetime.now().strftime('%d-%m-%y-%H-%M-%S')

    # === CSV Log File Setup === 
    try:
        csv_file = open(filename, mode='a', newline='',  encoding="utf-8")
        csv_writer = csv.writer(csv_file)
    except Exception as e:
        inst.close()
        mainExit(f"Failed to open CSV log file: {e}")

    # Get measurements on both screens
    measure1 = inst.query('CONF:FUNC?').strip()
    measure2 = inst.query('CONF2:FUNC?').strip()

    # Get measurement name if valid measurement or else the measure itself
    measure1 = next((measures_desp[i] for i, x in enumerate(measures_lst) if x == measure1), measure1)
    measure2 = next((measures_desp[i] for i, x in enumerate(measures_lst) if x == measure2), measure2)

    # Log the recorded data in a csv file
    csv_writer.writerow([timestamp_now, measure1, reading[0], measure2, reading[1]])

    csv_file.close() # Close csv file to save logged data

    return timestamp_now, measure1, measure2, reading

# Configure device parameters
def device_config(screen = ""):
    # Get valid measurement quantity to measure from the device
    while True:
        try:
            # Get measure to display on screen
            measure = input("Enter one of the above: ").upper()
            list_idx = measures_lst.index(measure) # Get number or measurement if listed in the array
            break # Break if measurement is valid

        except ValueError:
            print("Invalid Input\n")
    
    sub_measure = "" # sub measurement quantity

    # Get required parameters for different measurements
    match measure:
        case "NON":
            # Turn OFF Screen 2 if no secondary measurement required
            inst.write('CONF2:OFF')
            return
        
        case "VOLT" | "CURR":
            # Get type of voltage/current to measure (AC or DC)
            sub_measure = ":" + input(f"Measure DC {measure} or AC {measure}: ").upper()
            if sub_measure != ":AC": sub_measure = ":DC"

        case "TEMP":
           # Get Type of Temperature to measure (TCO, RTD, or FRTD)
           print("Temperature Setting:")
           print("1. Temperature thermocouple (TCO)\n2. 2W RTD (RTD)\n3. 4W RTD (FRTD)")
           sub_measure = ":" + input("Enter one of the above: ").upper()

        case "RES":
            # Get type of Resistance to measure (2W or 4W)
            res_type = input("Measure for 2W or 4W? ").upper()
            measure = "FRES" if res_type == "4W" else "RES"

    # Get range and resolution to set to device
    if measure != "TEMP":
        # Get the range and resolution to input
        qty_range = input(f"Enter the range for {measures_desp[list_idx]} or MAX/ MIN/ DEF: ").upper()
        qty_resolution = "," + input(f"Enter the resolution to measure for {measures_desp[list_idx]} or MAX/ MIN/ DEF: ").upper()
        
        # Set range as Default if is a valid numer or is not MAX or MIN
        if not qty_range.isnumeric() and qty_range != "MAX" and qty_range != "MIN":
            qty_range = "DEF"

        # Set resolution as Default if is a valid numer or is not MAX or MIN
        if not qty_resolution.isnumeric() and qty_resolution != ",MAX" and qty_resolution != ",MIN":
            qty_resolution = ",DEF"
    else:
        # Temperature has no parameters to input
        qty_range, qty_resolution = "", ""

    try:
        # Setting device for given configuration
        measure = measure + sub_measure # Combine measure and sub measure to parse to device
        params = qty_range + qty_resolution # Combine the parameters to parse to device
        
        # Set configurations to device
        set_config(inst, screen, measure, params)

        # Write data collection rate to device
        inst.write(f'SENS:DET:RATE {data_rate}')
        time.sleep(DWELL_TIME) # Time for device to stabalize

    except Exception as e:
        # Display any Errors encountered while parsing commands to the device
        inst.close()
        mainExit(f"Error sending configuration commands: {e}")

    return measure

def main():
    global data_rate, inst

    # Setup Output Directory
    os.makedirs(LOG_DIR, exist_ok=True)

    # Initialize VISA Resource Manager for instrument communication
    rm = pyvisa.ResourceManager()  # Create a resource manager instance

    # Check if instrument is in given when run via main.py
    try:
        inst_address = sys.argv[1]
    except IndexError:
        # Get list of connected devices and their address
        connected_devices, all_addresses = instrumentCheck.find_visa_device()

        # Get VISA address for the connected instrument
        if "GDM8261A" in connected_devices:
            inst_address = all_addresses[connected_devices.index("GDM8261A")]
        else:
            # Print Error if device connection was not found
            mainExit("Error: Device Not Found\n")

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

    # Get the user's input for the test name, which will be included in the CSV filename
    testname = input("Enter Testname: ")

    # Get rate to measure data for collecting
    data_rate = input("Enter data collection rate (S, M, or F): ").upper()

    filename = fileInit(inst, testname) # Initialize csv file for logging data from device

    # === Device Configuration for Screen 1 ===
    print('\nScreen 1 Quantity to Measure:')
    print('1. Voltage (VOLT)\n2. Current (CURR)\n3. Resistance (RES)\n4. Frequency (FREQ)\n' \
        '5. Period (PER)\n6. Temperature (TEMP)\n')
    measure = device_config()

    # Temperature cannot be measured simultaneously with other quantities
    if measure.split(":")[0] != "TEMP":
        # === Device Configuration for Screen 2 ===
        print('\nScreen 2 Quantity to Measure:')
        print('1. Voltage (VOLT)\n2. Current (CURR)\n3. Resistance (RES)\n4. Frequency (FREQ)\n' \
            '5. Period (PER)\n6. None (NON)')
        device_config(2)

    while True:
        try:
            log_duration = float(input("Log Data Duration (sec): "))
            break
        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

    # Initialize Data Logging
    print(f"Logging started for {log_duration} seconds...")

    # === Measurement Loop ===
    try:
        start_time = time.time() # Start time to log data

        # Log while duration is less than log time duration
        while time.time() - start_time < log_duration:
            timestamp, measure1, measure2, reading = fetch_data(inst, filename) # Fetch and log data from device to a csv file
            
            print(f"{timestamp} | {measure1} {reading[0]} | {measure2} {reading[1]}")


    except KeyboardInterrupt:
        # Display if user stopping the terminal from running and logging data
        print("\nLogging interrupted by user.")

    finally:
        inst.write('*RST')
        inst.close()
        print(f"\nLogging complete. Data saved to: {filename}")
        # [cite_start]Generate plot from CSV data [cite: 1]
        plot_utils.generate_plot_from_csv(filename, testname, x_col="Timestamp", y_cols=["Value 1", "Value 2"]) # Added plotting call [cite: 1]

if __name__ == "__main__":
    main()