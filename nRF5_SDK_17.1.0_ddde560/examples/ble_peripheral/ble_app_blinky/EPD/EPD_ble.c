/* Copyright (c) 2012 Nordic Semiconductor. All Rights Reserved.
 *
 * The information contained herein is property of Nordic Semiconductor ASA.
 * Terms and conditions of usage are described in detail in NORDIC
 * SEMICONDUCTOR STANDARD SOFTWARE LICENSE AGREEMENT.
 *
 * Licensees are granted free, non-transferable use of the information. NO
 * WARRANTY of ANY KIND is provided. This heading must NOT be removed from
 * the file.
 *
 */

#include "ble_srv_common.h"
#include "boards.h"
#include "nordic_common.h"
#include "nrf_delay.h"
#include "nrf_log.h"
#include "nrf_log_ctrl.h"
#include "nrf_log_default_backends.h"
#include <stdint.h>
#include <string.h>

#include "EPD_2in13_SSD1680.h"
#include "EPD_4in2BWR_SSD1619.h"
#include "EPD_ble.h"

#define BLE_EPD_CONFIG_ADDR                                                    \
  (NRF_FICR->CODEPAGESIZE * (NRF_FICR->CODESIZE - 1)) // Last page of the flash
#define BLE_EPD_BASE_UUID                                                      \
  {{0XEC, 0X5A, 0X67, 0X1C, 0XC1, 0XB6, 0X46, 0XFB, 0X8D, 0X91, 0X28, 0XD8,    \
    0X22, 0X36, 0X75, 0X62}}
#define BLE_UUID_EPD_CHARACTERISTIC 0x0002

#define ARRAY_SIZE(arr) (sizeof(arr) / sizeof((arr)[0]))
#define EPD_CONFIG_SIZE (sizeof(epd_config_t) / sizeof(uint8_t))

/** EPD drivers */
static epd_driver_t epd_drivers[] = {
    {EPD_DRIVER_2IN13, EPD_2IN13_Init, EPD_2IN13_Clear, EPD_2IN13_SendCommand,
     EPD_2IN13_SendData, EPD_2IN13_TurnOnDisplay, EPD_2IN13_Sleep},
    {EPD_DRIVER_2IN13, EPD_2IN13_Init, EPD_2IN13_Clear, EPD_2IN13_SendCommand,
     EPD_2IN13_SendData, EPD_2IN13_TurnOnDisplay, EPD_2IN13_Sleep},
    {EPD_DRIVER_4IN2B_V2, EPD_4IN2_V2_Init, EPD_4IN2_V2_Clear,
     EPD_4IN2_V2_SendCommand, EPD_4IN2_V2_SendData, EPD_4IN2_V2_TurnOnDisplay,
     EPD_4IN2_V2_Sleep}};

static uint32_t sendcount = 0;
static uint32_t color = EPD_COLOR_BW;

static epd_driver_t *epd_driver_get(uint8_t id) {
  for (uint8_t i = 0; i < ARRAY_SIZE(epd_drivers); i++) {
    if (epd_drivers[i].id == id) {
      return &epd_drivers[i];
    }
  }
  return NULL;
}

/**@brief Function for handling the @ref BLE_GAP_EVT_CONNECTED event from the
 * S110 SoftDevice.
 *
 * @param[in] p_epd     EPD Service structure.
 * @param[in] p_ble_evt Pointer to the event received from BLE stack.
 */
static void on_connect(ble_epd_t *p_epd, ble_evt_t *p_ble_evt) {
  if (p_epd->config.led_pin != 0xFF) {
    nrf_gpio_pin_toggle(p_epd->config.led_pin);
  }
  p_epd->conn_handle = p_ble_evt->evt.gap_evt.conn_handle;
  DEV_Module_Init();
}

void epd_service_process(ble_epd_t *p_epd, uint8_t *p_data, uint16_t length) {
  if (p_data == NULL || length <= 0)
    return;
  NRF_LOG_INFO("[EPD]: CMD=0x%02x, LEN=%d", p_data[0], length);

  switch (p_data[0]) {
  case EPD_CMD_SET_PINS:
    if (length < 8)
      return;
    break;

  case EPD_CMD_INIT:
    if (length > 1) {
#ifdef SORAFREE_4IN2
      epd_driver_t *driver = epd_driver_get(EPD_DRIVER_4IN2B_V2);
#else
      epd_driver_t *driver = epd_driver_get(EPD_DRIVER_2IN13);
#endif
      if (driver != NULL) {
        p_epd->driver = driver;
        p_epd->config.driver_id = driver->id;
      } else {
        // Fallback to default driver
#ifdef SORAFREE_4IN2
        p_epd->driver = &epd_drivers[2];  // 4.2" driver at index 2
        p_epd->config.driver_id = EPD_DRIVER_4IN2B_V2;
#else
        p_epd->driver = &epd_drivers[0];  // 2.13" driver at index 0
        p_epd->config.driver_id = EPD_DRIVER_2IN13;
#endif
      }
    }
    NRF_LOG_INFO("[EPD]: DRIVER=%d", p_epd->driver->id);
    p_epd->driver->init();
    sendcount = 0;
    break;

  case EPD_CMD_CLEAR:
    NRF_LOG_INFO("[EPD]: Processing EPD_CMD_CLEAR (driver_id=%d)", p_epd->driver->id);
    p_epd->driver->clear();
    NRF_LOG_INFO("[EPD]: EPD_CMD_CLEAR completed");
    break;

  case EPD_CMD_SEND_COMMAND:
    NRF_LOG_INFO("EPD_CMD_SEND_COMMAND: %s",
                 p_data[1] == EPD_COLOR_MODE_CMD_BW    ? "BW"
                 : p_data[1] == EPD_COLOR_MODE_CMD_RED ? "RED"
                                                       : "UNKNOWN");
    if (length < 2)
      return;
    if (p_data[1] == EPD_COLOR_MODE_CMD_BW) {
      p_epd->driver->send_command(0x24);
      color = EPD_COLOR_BW;
    } else if (p_data[1] == EPD_COLOR_MODE_CMD_RED) {
      p_epd->driver->send_command(0x26);
      color = EPD_COLOR_RED;
      sendcount = 0;
    }
    break;

  case EPD_CMD_SEND_DATA:
    for (UWORD i = 0; i < length - 1; i++) {
      if (color == EPD_COLOR_RED)
        p_epd->driver->send_data(~p_data[i + 1]);
      else
        p_epd->driver->send_data(p_data[i + 1]);
      sendcount++;
    }
    NRF_LOG_INFO("EPD_CMD_SEND_DATA: %d", sendcount);
    break;

  case EPD_CMD_DISPLAY:
    NRF_LOG_INFO("EPD_CMD_DISPLAY: %d", sendcount);
    // Only clear red channel if we haven't sent any red data AND display supports RED
    // 2.13" display is B/W only, doesn't need RED channel clearing
    // 4.2" display supports B/W/R, needs RED channel if not sent
    if (color == EPD_COLOR_BW && p_epd->driver->id == EPD_DRIVER_4IN2B_V2) {
      NRF_LOG_INFO("Clearing red channel (no red data sent, 3-color display)");
      p_epd->driver->send_command(0x26);
      uint32_t buffer_size = (EPD_4IN2_V2_WIDTH / 8) * EPD_4IN2_V2_HEIGHT;  // 15000 bytes
      NRF_LOG_INFO("Clearing red channel with %d bytes", buffer_size);
      for (uint32_t i = 0; i < buffer_size; i++)
        p_epd->driver->send_data(0xFF); // 0xFF = no red pixels
    } else if (p_epd->driver->id == EPD_DRIVER_2IN13) {
      NRF_LOG_INFO("Skipping red channel clear (2-color display)");
    }
    p_epd->driver->display();
    DEV_Delay_ms(500);
    break;

  case EPD_CMD_SLEEP:
    p_epd->driver->sleep();
    DEV_Delay_ms(200);
    break;

  case EPD_CMD_DRAW:
    NRF_LOG_INFO("EPD_CMD_DRAW");
    if (length < 4)
      return;

    uint8_t draw_color = p_data[1];    // 0=B/W, 1=RED
    uint8_t draw_mode = p_data[2];     // 0=FULL, 1=PARTIAL
    uint8_t draw_lut = p_data[3];      // 0=NO_LUT, 1=USE_LUT

    NRF_LOG_INFO("  color=%s mode=%s lut=%s",
                 draw_color == 0 ? "BW" : "RED",
                 draw_mode == 0 ? "FULL" : "PARTIAL",
                 draw_lut == 0 ? "NO_LUT" : "USE_LUT");

    // For 2.13" display: only B/W, FULL, NO_LUT supported
    if (draw_color == EPD_DRAW_BW) {
      p_epd->driver->send_command(0x24);  // B/W register
      color = EPD_COLOR_BW;
      sendcount = 0;
    } else if (draw_color == EPD_DRAW_RED && p_epd->config.colors >= 3) {
      // RED channel only if display supports it
      p_epd->driver->send_command(0x26);  // RED register
      color = EPD_COLOR_RED;
      sendcount = 0;
    } else {
      NRF_LOG_WARNING("Unsupported draw color: %d (display colors=%d)",
                      draw_color, p_epd->config.colors);
    }
    break;

  case EPD_CMD_PARTIAL:
    NRF_LOG_INFO("EPD_CMD_PARTIAL");
    if (length < 9)
      return;

    uint16_t partial_x = (p_data[1] << 8) | p_data[2];
    uint16_t partial_y = (p_data[3] << 8) | p_data[4];
    uint16_t partial_w = (p_data[5] << 8) | p_data[6];
    uint16_t partial_h = (p_data[7] << 8) | p_data[8];

    NRF_LOG_INFO("  region: x=%d y=%d w=%d h=%d",
                 partial_x, partial_y, partial_w, partial_h);

    // For 2.13" display: partial update not supported yet
    if (p_epd->config.support_partial == 0) {
      NRF_LOG_WARNING("Partial update not supported on this display");
      return;
    }

    // TODO: Implement partial update logic when supported
    break;

  case EPD_CMD_GET_CONFIG:
    NRF_LOG_INFO("EPD_CMD_GET_CONFIG");
    // Send config back to client via BLE notification
    ble_epd_string_send(p_epd, (uint8_t *)&p_epd->config, sizeof(epd_config_t));
    break;

  case EPD_CMD_SET_CONFIG:
    NRF_LOG_INFO("EPD_CMD_SET_CONFIG\n");
    break;

  case EPD_CMD_SYS_RESET:
    NRF_LOG_INFO("EPD_CMD_SYS_RESET\n");
    NVIC_SystemReset();
    break;

  case EPD_CMD_SYS_SLEEP:
    NRF_LOG_INFO("EPD_CMD_SYS_SLEEP\n");
    ble_epd_sleep_prepare(p_epd);
    sd_power_system_off();
    break;

  case EPD_CMD_CFG_ERASE:
    NRF_LOG_INFO("EPD_CMD_CFG_ERASE\n");
    NVIC_SystemReset();
    break;

  default:
    break;
  }
}

/**@brief Function for handling the @ref BLE_GATTS_EVT_WRITE event from the S110
 * SoftDevice.
 *
 * @param[in] p_epd     EPD Service structure.
 * @param[in] p_ble_evt Pointer to the event received from BLE stack.
 */

static uint32_t epd_service_init(ble_epd_t *p_epd) {
  ble_uuid128_t base_uuid = BLE_EPD_BASE_UUID;
  ble_uuid_t ble_uuid;
  uint32_t err_code;

  err_code = sd_ble_uuid_vs_add(&base_uuid, &ble_uuid.type);
  if (err_code != NRF_SUCCESS) {
    return err_code;
  }

  ble_uuid.uuid = BLE_UUID_EPD_SERVICE;
  err_code = sd_ble_gatts_service_add(BLE_GATTS_SRVC_TYPE_PRIMARY, &ble_uuid,
                                      &p_epd->service_handle);
  if (err_code != NRF_SUCCESS) {
    return err_code;
  }
#if 1
  ble_gatts_char_md_t char_md;
  ble_gatts_attr_md_t cccd_md;
  ble_gatts_attr_t attr_char_value;
  ble_uuid_t char_uuid;
  ble_gatts_attr_md_t attr_md;

  memset(&cccd_md, 0, sizeof(cccd_md));
  cccd_md.vloc = BLE_GATTS_VLOC_STACK;
  BLE_GAP_CONN_SEC_MODE_SET_OPEN(&cccd_md.read_perm);
  BLE_GAP_CONN_SEC_MODE_SET_OPEN(&cccd_md.write_perm);

  memset(&char_md, 0, sizeof(char_md));
  char_md.char_props.read = 1;
  char_md.char_props.notify = 1;
  char_md.char_props.write = 1;
  char_md.char_props.write_wo_resp = 1;
  char_md.p_cccd_md = &cccd_md;

  char_uuid.type = ble_uuid.type;
  char_uuid.uuid = BLE_UUID_EPD_CHARACTERISTIC;

  memset(&attr_md, 0, sizeof(attr_md));
  BLE_GAP_CONN_SEC_MODE_SET_OPEN(&attr_md.read_perm);
  BLE_GAP_CONN_SEC_MODE_SET_OPEN(&attr_md.write_perm);
  // Use USER memory location for large MTU writes (MTU=247 requires ~244 byte buffer)
  // STACK location has limited space and cannot handle large writes
  attr_md.vloc = BLE_GATTS_VLOC_USER;
  attr_md.vlen = 1;  // Variable length attribute

  memset(&attr_char_value, 0, sizeof(attr_char_value));
  attr_char_value.p_uuid = &char_uuid;
  attr_char_value.p_attr_md = &attr_md;
  attr_char_value.init_len = sizeof(uint8_t);
  attr_char_value.init_offs = 0;
  attr_char_value.max_len = BLE_EPD_MAX_DATA_LEN;

  // Allocate user buffer for large MTU writes
  static uint8_t char_value_buffer[BLE_EPD_MAX_DATA_LEN];
  attr_char_value.p_value = char_value_buffer;

  err_code = sd_ble_gatts_characteristic_add(
      p_epd->service_handle, &char_md, &attr_char_value, &p_epd->char_handles);
#else
  ble_add_char_params_t add_char_params;
  memset(&add_char_params, 0, sizeof(add_char_params));
  add_char_params.uuid = BLE_UUID_EPD_CHARACTERISTIC;
  add_char_params.uuid_type = ble_uuid.type;
  add_char_params.init_len = sizeof(uint8_t);
  add_char_params.max_len = BLE_EPD_MAX_DATA_LEN;
  add_char_params.char_props.read = 1;
  add_char_params.char_props.write = 1;

  add_char_params.read_access = SEC_OPEN;
  add_char_params.write_access = SEC_OPEN;

  err_code = characteristic_add(p_epd->service_handle, &add_char_params,
                                &p_epd->char_handles);

#endif
  return err_code;
}

static void epd_config_init(ble_epd_t *p_epd) {
  // bool is_empty_config = true;

  // load config
  /*
  EPD_MOSI_PIN = p_epd->config.mosi_pin;
  EPD_SCLK_PIN = p_epd->config.sclk_pin;
  EPD_CS_PIN = p_epd->config.cs_pin;
  EPD_DC_PIN = p_epd->config.dc_pin;
  EPD_RST_PIN = p_epd->config.rst_pin;
  EPD_BUSY_PIN = p_epd->config.busy_pin;
  EPD_BS_PIN = p_epd->config.bs_pin;
  */
#ifdef SORAFREE_4IN2
  p_epd->driver = epd_driver_get(EPD_DRIVER_4IN2B_V2);
  if (p_epd->driver == NULL) {
    p_epd->driver = &epd_drivers[2];
  }
  p_epd->config.driver_id = EPD_DRIVER_4IN2B_V2;
  p_epd->config.width = EPD_4IN2_V2_WIDTH;
  p_epd->config.height = EPD_4IN2_V2_HEIGHT;
  p_epd->config.colors = 3;  // B/W/Red
  p_epd->config.support_lut = 0;
  p_epd->config.support_partial = 0;
#else
  p_epd->driver = epd_driver_get(EPD_DRIVER_2IN13);
  if (p_epd->driver == NULL) {
    p_epd->driver = &epd_drivers[1];
  }
  p_epd->config.driver_id = EPD_DRIVER_2IN13;
  p_epd->config.width = EPD_2IN13_WIDTH;     // 128
  p_epd->config.height = EPD_2IN13_HEIGHT;   // 250
  p_epd->config.colors = 2;  // B/W only
  p_epd->config.support_lut = 0;
  p_epd->config.support_partial = 0;
#endif
}

void ble_epd_sleep_prepare(ble_epd_t *p_epd) {
  // Turn off led
  bsp_board_led_off(BSP_BOARD_LED_0);
}

uint32_t ble_epd_init(ble_epd_t *p_epd) {
  if (p_epd == NULL) {
    return NRF_ERROR_NULL;
  }

  // Initialize the service structure.
  p_epd->conn_handle = BLE_CONN_HANDLE_INVALID;
  p_epd->is_notification_enabled = false;

  epd_config_init(p_epd);

  // Init led pin
  /*
  if (p_epd->config.led_pin != 0xFF)
  {
      nrf_gpio_cfg_output(p_epd->config.led_pin);
      nrf_gpio_pin_clear(p_epd->config.led_pin);
      nrf_delay_ms(50);
      nrf_gpio_pin_set(p_epd->config.led_pin);
  }
  */

  // Add the service.
  return epd_service_init(p_epd);
}

uint32_t ble_epd_string_send(ble_epd_t *p_epd, uint8_t *p_string,
                             uint16_t length) {
  ble_gatts_hvx_params_t hvx_params;
  // NRF_LOG_INFO("p_epd->conn_handle %d, is_notification_enabled %d\n",
  // p_epd->conn_handle, p_epd->is_notification_enabled);

  if (p_epd == NULL) {
    return NRF_ERROR_NULL;
  }

  if ((p_epd->conn_handle == BLE_CONN_HANDLE_INVALID) ||
      (!p_epd->is_notification_enabled)) {
    return NRF_ERROR_INVALID_STATE;
  }

  if (length > BLE_EPD_MAX_DATA_LEN) {
    return NRF_ERROR_INVALID_PARAM;
  }

  memset(&hvx_params, 0, sizeof(hvx_params));

  hvx_params.handle = p_epd->char_handles.value_handle;
  hvx_params.p_data = p_string;
  hvx_params.p_len = &length;
  hvx_params.type = BLE_GATT_HVX_NOTIFICATION;

  return sd_ble_gatts_hvx(p_epd->conn_handle, &hvx_params);
}
