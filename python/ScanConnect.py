from bluepy.btle import Scanner, Peripheral, UUID

from PIL import Image, ImageDraw, ImageFont

def draw_text_on_canvas(text):
    # Create a 400x300 canvas with a white background
    canvas_width = 400
    canvas_height = 300
    image = Image.new('RGB', (canvas_width, canvas_height), 'white')

    # Initialize the drawing context
    draw = ImageDraw.Draw(image)

    # Define the font
    font = ImageFont.load_default()

    # Calculate the position to center the text
    text_width, text_height = draw.textsize(text, font=font)
    text_x = (canvas_width - text_width) // 2
    text_y = (canvas_height - text_height) // 2

    # Draw the text on the canvas
    draw.text((text_x, text_y), text, fill='black', font=font)

    # Save the image to a file
    image.save('canvas.png')

    print("Image saved as canvas.png")



# Scan for BLE devices
scanner = Scanner()
devices = scanner.scan(10.0)

input_text = "Hello, World!"
draw_text_on_canvas(input_text)

# Print available devices
for dev in devices:
    print(f"Device {dev.addr} ({dev.addrType}), RSSI={dev.rssi} dB")

# Replace with your device's address and the service/characteristic UUIDs
device_address = "XX:XX:XX:XX:XX:XX"
service_uuid = UUID("XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX")
characteristic_uuid = UUID("XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX")

# Connect to the device
print(f"Connecting to {device_address}")
device = Peripheral(device_address)

# Get the service and characteristic
service = device.getServiceByUUID(service_uuid)
characteristic = service.getCharacteristics(characteristic_uuid)[0]

# Write data to the characteristic
data = b'\x01\x02\x03\x04'  # Replace with your data
characteristic.write(data)

print("Data written successfully")

# Disconnect from the device
device.disconnect()

