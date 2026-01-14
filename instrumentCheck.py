"""
Script to detect and list all connected VISA-compliant instruments.

The script uses the PyVISA library to search for and identify all currently connected VISA devices.
If any compatible devices are found, they will be listed in the output.

Requirements:
- Python 3.x
- PyVISA: A Python library for communicating with instruments using the VISA standard.

"""
import pyvisa

def find_visa_device():
    devices = [] # List of all connected visa devices
    addresses = [] # List of all connected visa device addresses

    try:
        rm = pyvisa.ResourceManager()
        instruments = rm.list_resources()
    except Exception as e:
        # Display any instances of an error
        print(f"Error: {e}")
        return (0,0) # return no devices and no instrument address

    if not instruments:
        print("No VISA instruments found.")
        return (0,0) # return no devices and no instrument address

    for resource in instruments:
        try:
            with rm.open_resource(resource) as inst:
                inst.timeout = 2000  # Set timeout to 2 seconds

                idn = inst.query("*IDN?") # Get Device ID
                devices.append(idn.split(",")[1].strip()) # Add connected devices name
                addresses.append(resource) # Add resource address to list to return

        except Exception as e:
            print(f"Could not connect to {resource}: {e}")
    
    return (devices, addresses) # return devices list and their respective instrument addresses

if __name__ == "__main__":
    devices, addresses = find_visa_device()
    print(f'Connected Devices: {devices}')