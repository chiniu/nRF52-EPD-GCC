#!/bin/bash

# Flash script for SORAFREE 4.2" EPD device using OpenOCD
# Usage: ./flash_sorafree.sh [options]
# Options:
#   --app-only     Flash only the application (skip SoftDevice)
#   --softdev-only Flash only the SoftDevice
#   --erase        Erase chip before flashing
#   --build        Build firmware before flashing
#   --help         Show this help

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SDK_ROOT="../../../../../.."
SOFTDEVICE_HEX="$SDK_ROOT/components/softdevice/s112/hex/s112_nrf52_7.2.0_softdevice.hex"
APP_HEX="_build/nrf52810_xxaa_sorafree_4in2.hex"

# OpenOCD configuration
OPENOCD_INTERFACE="interface/stlink-v2.cfg"
OPENOCD_TARGET="target/nrf52.cfg"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if OpenOCD is available
check_openocd() {
    if ! command -v openocd &> /dev/null; then
        print_error "OpenOCD is not installed or not in PATH"
        print_info "Install OpenOCD: sudo apt-get install openocd"
        exit 1
    fi
    print_info "OpenOCD found: $(openocd --version 2>&1 | head -n1)"
}

# Function to check if ST-Link device is connected
check_device() {
    print_info "Checking for ST-Link device..."
    if ! openocd -f "$OPENOCD_INTERFACE" -f "$OPENOCD_TARGET" -c "init; exit" &>/dev/null; then
        print_error "No ST-Link device found"
        print_info "Make sure your ST-Link debugger is connected and nRF52 device is powered"
        exit 1
    fi
    print_success "ST-Link device detected"
}

# Function to build firmware
build_firmware() {
    print_info "Building SORAFREE 4.2\" firmware..."
    make clean &>/dev/null
    if make SORAFREE_4IN2 &>/dev/null; then
        print_success "Firmware built successfully"
    else
        print_error "Failed to build firmware"
        exit 1
    fi
}

# Function to erase chip
erase_chip() {
    print_info "Erasing chip..."
    if openocd -f "$OPENOCD_INTERFACE" -f "$OPENOCD_TARGET" -c "init; halt; nrf5 mass_erase; exit" &>/dev/null; then
        print_success "Chip erased successfully"
    else
        print_error "Failed to erase chip"
        exit 1
    fi
}

# Function to flash SoftDevice
flash_softdevice() {
    print_info "Flashing SoftDevice..."
    if [ ! -f "$SOFTDEVICE_HEX" ]; then
        print_error "SoftDevice hex file not found: $SOFTDEVICE_HEX"
        exit 1
    fi
    
    if openocd -f "$OPENOCD_INTERFACE" -f "$OPENOCD_TARGET" -c "program $SOFTDEVICE_HEX verify reset exit" &>/dev/null; then
        print_success "SoftDevice flashed successfully"
    else
        print_error "Failed to flash SoftDevice"
        exit 1
    fi
}

# Function to flash application
flash_application() {
    print_info "Flashing application..."
    if [ ! -f "$APP_HEX" ]; then
        print_error "Application hex file not found: $APP_HEX"
        print_info "Run with --build option to build firmware first"
        exit 1
    fi
    
    if openocd -f "$OPENOCD_INTERFACE" -f "$OPENOCD_TARGET" -c "program $APP_HEX verify reset exit" &>/dev/null; then
        print_success "Application flashed successfully"
    else
        print_error "Failed to flash application"
        exit 1
    fi
}

# Function to show help
show_help() {
    cat << EOF
Flash script for SORAFREE 4.2" EPD device using OpenOCD

Usage: $0 [options]

Options:
    --app-only      Flash only the application (skip SoftDevice)
    --softdev-only  Flash only the SoftDevice
    --erase         Erase chip before flashing
    --build         Build firmware before flashing
    --help          Show this help

Examples:
    $0                    # Flash both SoftDevice and application
    $0 --build            # Build and flash both
    $0 --erase --build    # Erase, build, and flash both
    $0 --app-only         # Flash only application
    $0 --softdev-only     # Flash only SoftDevice

Requirements:
    - OpenOCD installed
    - ST-Link V2 debugger connected
    - nRF52 device powered and connected to ST-Link
EOF
}

# Parse command line arguments
BUILD_FIRMWARE=false
ERASE_CHIP=false
FLASH_SOFTDEV=true
FLASH_APP=true

while [[ $# -gt 0 ]]; do
    case $1 in
        --build)
            BUILD_FIRMWARE=true
            shift
            ;;
        --erase)
            ERASE_CHIP=true
            shift
            ;;
        --app-only)
            FLASH_SOFTDEV=false
            FLASH_APP=true
            shift
            ;;
        --softdev-only)
            FLASH_SOFTDEV=true
            FLASH_APP=false
            shift
            ;;
        --help)
            show_help
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# Main execution
print_info "SORAFREE 4.2\" EPD Flash Script"
print_info "==============================="

# Change to script directory
cd "$SCRIPT_DIR"

# Check prerequisites
check_openocd
check_device

# Build firmware if requested
if [ "$BUILD_FIRMWARE" = true ]; then
    build_firmware
fi

# Erase chip if requested
if [ "$ERASE_CHIP" = true ]; then
    erase_chip
fi

# Flash SoftDevice if requested
if [ "$FLASH_SOFTDEV" = true ]; then
    flash_softdevice
fi

# Flash application if requested
if [ "$FLASH_APP" = true ]; then
    flash_application
fi

print_success "Flashing completed successfully!"
print_info "Device is ready to use"