"""
GWInstek PLR 3610
Constant Voltage Measurement Script
Author: Shaivi Nandi

This Python script is designed to interface with a GWInstek PLR 3610 power supply via the PyVISA 
library to constantly monitor voltage and current. It uses the efficient XSTATUS? command to
query the complete device status and log the results.

Requirements:

- Python 3.x
- PyVISA library for communication with VISA-compliant instruments
- NI-VISA drivers installed on your system
- GWInstek PLR drivers installed on the system
- A GWInstek PLR 3610 instrument connected via USB or GPIB

Note to future programmers:
This code will not work until the following fixes have been made:
    1. An RS-232 to USB convertor has been used to connect to the power supply
    2. You have used NI-Visa to make the query '*IDN?' to the device and replaced the name of the device in main.py
    3. You have all the necessary drivers installed.
Make sure to devise a test csv file after going through the main function of this file. 
"""
import pyvisa
import time
import os
import sys
import csv
import instrumentCheck
from datetime import datetime
import plot_utils # Added for plotting [cite: 1]

LOG_DIR = "Data"  # Folder to store CSV logs

class PLR3610():
    def __init__(self, v_lim=36, c_lim=10):
        self.v_lim = v_lim
        self.c_lim = c_lim
        self.inst = None
        self.rm = pyvisa.ResourceManager()
        os.makedirs(LOG_DIR, exist_ok=True)
    
    def mainExit(self, err):
        """ Exit out of the program if current program is run individually """
        if __name__ == "__main__":
            print(err)
            self.disconnect()
            exit(1)

    def connect(self, inst_address):
        """Establishes connection to the instrument"""
        try:
            self.inst = self.rm.open_resource(inst_address)
            self.inst.timeout = 10000  # 10 second timeout
            print(f"Connected to: {self.inst.query('*IDN?').strip()}")
            self.inst.write('*RST')
            self.inst.write('*CLS')
            return True
        except Exception as e:
            self.mainExit(f"Error connecting to instrument: {e}")
            return False

    def disconnect(self):
        """Closes the instrument connection."""
        if self.inst:
            self.inst.write(":OUTP OFF") # Turn output off before disconnecting
            self.inst.close()
            print("Instrument connection closed.")

    def find_and_connect_psu(self):
        """Finds a PLR3610 power supply and connects to it."""
        connected_devices, all_addresses = instrumentCheck.find_visa_device()
        if not connected_devices:
            self.mainExit("Error: No VISA devices found.")
            return False
            
        plr_found = False
        for i, device in enumerate(connected_devices):
            if "PLR3610" in device.upper():
                inst_address = all_addresses[i]
                plr_found = True
                return self.connect(inst_address)
        
        if not plr_found:
            self.mainExit("Error: PLR3610 Power Supply not found")  
            return False
    
    def fileInit(self, testname):
        """Initialise csv file for logging based on XSTATUS? output."""
        timestamp = datetime.now().strftime('%d-%m-%y-%H-%M-%S')
        filename = os.path.join(LOG_DIR, f"{testname}_PSU_PLR3610_{timestamp}.csv")
        with open(filename, mode="w", newline="", encoding="utf-8") as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerow([
                "Time", "Output Status", "CV/CC Status", "Output Voltage (V)", "Output Current (A)", 
                "Set Voltage (V)", "Set Current (A)", "OVP (V)", "UVP (V)", "OCP (A)"
            ])
        return filename
    
    def set_voltage(self, volts):
        """Function to set output voltage of power supply"""
        self.inst.write(f":VOLT {volts}")
        
    def set_current(self, amps):
        """Function to set output current of power supply"""
        self.inst.write(f":CURR {amps}")

    def toggle_output(self):
        """Checks the current output state and toggles it ON or OFF."""
        try:
            # Query just the output part for toggling
            current_state = int(self.inst.query("OUTPUT?").strip())
            new_state = 1 - current_state
            self.inst.write(f"OUTPUT {new_state}")
            new_state_str = "ON" if new_state == 1 else "OFF"
            return new_state_str
        except Exception as e:
            print(f"Error toggling output: {e}")
            return None

    def get_measures(self, filename):
        """
        Function to fetch and log the current status of the power supply using XSTATUS?
        """
        try:
            # Query the device for its complete status
            status_str = self.inst.query("XSTATUS?").strip()
            
            # The response is a comma-separated string: XSTATUS x1,x2,x3...x9
            status_list = status_str[8:].split(',')

            # Prepend the current timestamp for logging
            log_data = [datetime.now().strftime("%Y-%m-%d %H:%M:%S")] + status_list

            with open(filename, mode="a", newline="", encoding="utf-8") as csv_file:
                csv_writer = csv.writer(csv_file)
                csv_writer.writerow(log_data)
            
            return status_list
        except Exception as e:
            print(f"Error during measurement: {e}")
            return None
            
    def terminate_conn(self, filename=""):
        """Resets the instrument and prints a completion message."""
        self.inst.write("*RST")
        if filename:
            print(f"Test complete. Data logged in {filename}")
        else:
            print("Test complete.")


def main():
    """Provides a simple command-line interface for manual control."""
    PSU = PLR3610()

    if not PSU.find_and_connect_psu():
        return
    
    testname = input("Enter a base name for the log file: ")
    filename = PSU.fileInit(testname)
    print(f"Logging data to {filename}")

    try:
        while True:
            print("\n== PLR 3610 Power Supply Options ==")
            print("1. Set Voltage")
            print("2. Set Current")
            print("3. Toggle Output (ON/OFF)")
            print("4. Get Detailed Status")
            print("5. Exit")
           
            choice = input("Enter your choice (1-5): ")

            if choice == "1":
                try:
                    voltage = float(input("Enter voltage to set (V): "))
                    PSU.set_voltage(voltage)
                    print(f"Voltage set to {voltage}V")
                except ValueError:
                    print("Invalid input. Please enter a number.")
                except Exception as e:
                    print(f"Error setting voltage: {e}")
            
            elif choice == "2":
                try:
                    current = float(input("Enter current to set (A): "))
                    PSU.set_current(current)
                    print(f"Current set to {current}A")
                except ValueError:
                    print("Invalid input. Please enter a number.")
                except Exception as e:
                    print(f"Error setting current: {e}")

            elif choice == "3":
                new_state = PSU.toggle_output()
                if new_state:
                    print(f"Output turned {new_state}.")
            
            elif choice == "4":
                try:
                    status = PSU.get_measures(filename)
                    if status:
                        # Unpack the status list based on the XSTATUS? response format
                        out_stat_code = status[0]
                        cv_cc_code = status[1]
                        
                        out_stat = "ON" if out_stat_code == '1' else "OFF" # x1
                        cv_cc_stat = "CV" if cv_cc_code == '0' else "CC" # x2
                        if cv_cc_code == '2':
                           cv_cc_stat = "Other/Off"
                        
                        print("\n=== Power Supply Status ===")
                        print(f"  Output Status:      {out_stat}")
                        print(f"  Mode:               {cv_cc_stat}")
                        print(f"  Output Voltage:     {status[2]} V") # x3
                        print(f"  Output Current:     {status[3]} A") # x4
                        print("-----------------------------")
                        print(f"  Set Voltage:        {status[4]} V") # x5
                        print(f"  Set Current:        {status[5]} A") # x6
                        print("--- Protection Settings ---")
                        print(f"  Over-Voltage (OVP): {status[6]} V") # x7
                        print(f"  Under-Voltage (UVP):{status[7]} V") # x8
                        print(f"  Over-Current (OCP): {status[8]} A") # x9
                        print("===========================")
                except Exception as e:
                    print(f"Error getting status: {e}")
                
            elif choice == "5":
                print("Exiting...")
                break
            else:
                print("Invalid choice. Please enter a number between 1 and 5.")
                
    except KeyboardInterrupt:
        print("\nProgram interrupted by user.")
    except Exception as e:
        print(f"An unexpected error occurred in main function: {e}")
    finally:
        PSU.disconnect()
        plot_utils.generate_plot_from_csv(filename, testname, x_col="Time", y_cols=["Output Voltage (V)", "Output Current (A)"]) # Added plotting call [cite: 1]

if __name__ == "__main__":
    main()