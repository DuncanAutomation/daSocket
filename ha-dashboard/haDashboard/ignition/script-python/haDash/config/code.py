"""
Home Assistant dashboard: settings. Everything you may want to change is in this file.

The access token is NOT here and must never be: this file goes to git and into project exports.
See haDash.link.readToken for the two places the token can come from.
"""

# Home Assistant's WebSocket address, as the Gateway sees it. CHANGE THIS to your own address after importing.
URL = "ws://192.168.1.20:8123/api/websocket"

# The Gateway secret that holds the long-lived access token
# (Gateway web page > Platform > Security > Secret Providers, type "Internal").
SECRET_PROVIDER = "HomeAssistant"
SECRET_NAME = "token"

# The daSocket connection name. Different from the acceptance tests' "ha", so the two never collide.
CONNECTION = "ha-dashboard"

LAMP = "light.table_lamp"

# Every entity on the screen. Home Assistant only sends updates for these.
ENTITIES = [
    "sensor.pm2_sensor_pm25",
    "sensor.sun_next_setting",
    "sensor.sun_solar_elevation",
    "sensor.0xa4c138df52626d03_temperature",
    "sensor.balcony_temp_sensor_temperature_2",
    "sensor.0xa4c138df52626d03_humidity",
    "sensor.balcony_temp_sensor_humidity_2",
    LAMP,
]

# The entities that have a trend graph, and how much history to keep for them.
TREND_ENTITIES = [
    "sensor.pm2_sensor_pm25",
    "sensor.0xa4c138df52626d03_temperature",
    "sensor.balcony_temp_sensor_temperature_2",
    "sensor.0xa4c138df52626d03_humidity",
    "sensor.balcony_temp_sensor_humidity_2",
]
HISTORY_HOURS = 24

# True shows 5:03 PM, False shows 17:03.
CLOCK_12_HOUR = True
