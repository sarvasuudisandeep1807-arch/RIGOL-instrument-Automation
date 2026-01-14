"""
RIGOL-DL3021A
Electronic Load Monitoring Script

This Python script is designed to interface with a DL3000 series electronic load via the 
PyVISA library to constantly monitor voltage, current, power, and resistance. The user 
sets a costant mode, value level, and voltage/current limits. The script sets these quantities; 
measures the change in voltage, current, power, resistance; and logs the results in a CSV file for 
further analysis.

Requirements:
- Python 3.x
- PyVISA library for communication with VISA-compliant instruments
- NI-VISA drivers installed on your system
- USB Test and Measurement Device (IVI) driver installed on your system
- A DL300 series instrument connected via USB or GPIB
"""
import pyvisa
import time
import sys
import os
import csv
import instrumentCheck
from datetime import datetime
import plot_utils # Added for plotting [cite: 1]

# Input Parameters
modes = ["CURR", "VOLT", "RES", "POW"]
mode_desp = ["Current (A)", "Voltage (V)", "Resistance (Ω)", "Power (W)"]

LOG_DIR = "Data"  # Folder to store CSV logs
DWELL_TIME = .5  # Dwell time in seconds (time to wait between settings)

# Exit out of the program is current progarm is run individualy
def mainExit(err):
    if __name__ == "__main__":
        print(err)
        exit(1)

# Detect and display device error
def device_err(inst):
    err = inst.query(':SYST:ERR?') # Get Device error status

    # Display Error if, device raises one
    if err != '0,"No error"\n':
        print(f"\nElectronic Load Encountered an Error: {err.split(',')[1]}")
        # Turn off electronic load input
        inst.write(":SOUR:INP:STAT 0")
        
        mainExit("")
        # Close the instrument connection after measurements are complete
        inst.close()

# Set load mode and target value to device
def set_mode(inst, load_mode, target_val):
    # Set the device load mode
    inst.write(f":SOUR:FUNC {load_mode}")
    device_err(inst) # Exit if device gives an error

    # Set the value level for the given mode
    inst.write(f":SOUR:{load_mode}:LEV:IMM {target_val}")
    device_err(inst) # Exit if device gives an error

    # Turn on electronic load input
    inst.write(":SOUR:INP:STAT 1")
    device_err(inst) # Exit if device gives an error

# Set voltage and current limit to device
def set_limits(inst, load_mode, lim_type, limit):
    inst.write(f":SOUR:{load_mode}:{lim_type} {limit}")
    device_err(inst) # Exit if device gives an error

# Initialize csv file for logging data
def fileInit(testname):
    # Current timestamp for file naming
    timestamp = datetime.now().strftime('%d-%m-%y-%H-%M-%S')

    # Construct the filename for CSV data logging, including the test name and timestamp
    filename = os.path.join(LOG_DIR, f"{testname}_Load_DL3021A_{timestamp}.csv")

    # Open the CSV file for logging the data (write mode)
    with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:

        csv_writer = csv.writer(csv_file)   # Create a CSV writer object

        # Write header row to CSV to label the columns
        csv_writer.writerow(["Time", f"Constant Load Mode", "Measured Voltage (V)", 
                            "Measured Current (A)", "Measured Power (W)", "Measured Resistance (Ω)"])

    return filename

# Fetch and log measurements from the device to the csv file
def fetch_data(inst, filename):
    time.sleep(DWELL_TIME)  # Wait for the instrument to stabilize

    # Measure voltage, current, power, and resistance from the instrument
    measured_volt = float(inst.query(":MEAS:VOLT?"))
    measured_curr = float(inst.query(":MEAS:CURR?"))
    measured_pow = float(inst.query(":MEAS:POW?"))
    measured_res = float(inst.query(":MEAS:RES?"))
    device_err(inst) # Exit if device gives an error

    # Get device load mode
    loadMode = inst.query(":SOUR:FUNC?").strip()
    loadMode = modes[["CC", "CV", "CR", "CP"].index(loadMode)] # Get load mode name 
    target_val = inst.query(f":SOUR:{loadMode}:LEV:IMM?").strip()
    device_err(inst) # Exit if device gives an error

    with open(filename, mode="a", newline="", encoding="utf-8") as csv_file:
        csv_writer = csv.writer(csv_file)   # Create a CSV writer object

        # Get the current timestamp to log the measurement time
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Write the data (time, target resistance, measured values) to the CSV file
        csv_writer.writerow([current_time, f"{loadMode} {target_val}", measured_volt, measured_curr, 
                                measured_pow, measured_res]) 
        
        return (current_time, measured_volt, measured_curr, measured_pow, measured_res)

# Configure device parameters to measure and log quatities
def config_device(target_val, filename):
    try:
        # Set the device load mode and value
        set_mode(inst, load_mode, target_val)

        # Initialize Data Logging Duration
        try:
            log_duration = float(input("Log Data Duration (sec): "))
        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

        print("\nEnter Ctlr + c to stop loop.\n")
        time.sleep(DWELL_TIME)  # Wait for the instrument to stabilize
        start_time = time.time() # Start time to log data

        while time.time() - start_time < log_duration:  # Loop continuously
            # Measurement data detched from the device
            deviceData = fetch_data(inst, filename)

            (current_time, measured_volt, measured_curr, measured_pow, measured_res) = deviceData

            # Print the logged data to the console for real-time monitoring
            print(f'Time: {current_time} | Constant {mode_desp[mode_idx]}: {target_val}| '\
                  f'Measured Voltage (V): {measured_volt}| Measured Current (A): {measured_curr}| '\
                  f'Measured Power (W): {measured_pow}| Measured Resistance (Ω): {measured_res}')
   
    except KeyboardInterrupt:
        print("\nData Collection Interrupted.")  
         
    except Exception as e:
        # Print any errors encountered during the measurement process
        print(f"Error: {e}")

def main():
    global mode_idx, load_mode, inst  # Keep these accessible globally

    os.makedirs(LOG_DIR, exist_ok=True)  # create the storing directory

    # Initialize VISA Resource Manager for instrument communication
    rm = pyvisa.ResourceManager()  # Create a resource manager instance

    # Check if instrument is in given when run via main.py
    try:
        inst_address = sys.argv[1]
    except IndexError:
        # Get list of connected devices and their address
        connected_devices, all_addresses = instrumentCheck.find_visa_device()

        # Get VISA address for the connected instrument
        if "DL3021A" in connected_devices:
            inst_address = all_addresses[connected_devices.index("DL3021A")]
        else:
            # Print Error if device connection was not found
            mainExit("Error: Device Not Found\n")

    # Open the instrument connection using the VISA address
    try:
        inst = rm.open_resource(inst_address)
        print(f"Connected to: {inst.query('*IDN?').strip()}") # Print the instrument's identity (IDN query)

    except Exception as e:
        # Print any errors encountered during the measurement process
        mainExit(f"Error: {e}")

    # Get the user's input for the test name, which will be included in the CSV filename
    testname = input("Enter Testname: ")

    # Get valid load mode setting
    print('Load Mode:\n1. Constant Current (CURR)\n2. Constant Voltage (VOLT)\n'
          '3. Constant Resistance (RES)\n4. Constant Power (POW)')

    while True:
        try:
            # Get the constant load mode to set to the device
            load_mode = input("Enter the Load Mode: ").upper()

            # Check if user input is a valid mode from the modes list
            mode_idx = modes.index(load_mode)
            break
        except ValueError:
            print("Invalid Input\n") # Print if user input is not valid

    while True:
        try:
            # Get Voltage Limit (V) to set on the elecronic load
            Vlim = int(input("Enter Voltage limit (V): "))
            if(Vlim < 4 or Vlim > 150): # Check if user input in within the acceptable range
                print("Invalid input. Voltage Limit is not in range")
                continue
                
            # Get Current Limit (A) to set on the elecronic load
            Ilim = int(input("Enter Current limit (A): "))
            if(Ilim > 70 or Ilim < 0):# Check if user input in within the acceptable range
                print("Invalid input. Current Limit is not in range")
            else: break

        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

    filename = fileInit(testname)

    inst.write('*CLS') # Clears all the event registers.
    inst.write('*RST') # Reset device to deafult settings

    # Set voltage and current limit to device
    set_limits(inst, load_mode, "VLIM", Vlim)
    set_limits(inst, load_mode, "ILIM", Ilim)

    while True:
        try:
            # Get target value and try to convert to floating point
            target_val = float(input(f"Enter Target {mode_desp[mode_idx]}, -1 To Exit: "))

            if target_val >= 0:
                config_device(target_val, filename)   
            else: break 

        except Exception as e:
            # Print any errors encountered during the measurement process
            print(f"Error: {e}")

    # Turn off electronic load input
    inst.write(":SOUR:INP:STAT 0")
    
    # Close the instrument connection after measurements are complete
    inst.close()
    print(f"Test complete. Data logged in {filename}")  # Print completion message with file location
    
    # [cite_start]Generate plot from CSV data [cite: 1]
    plot_utils.generate_plot_from_csv(filename, testname, x_col="Time", y_cols=["Measured Voltage (V)", "Measured Current (A)", "Measured Power (W)", "Measured Resistance (Ω)"]) # Added plotting call [cite: 1]


if __name__ == "__main__":
    main()