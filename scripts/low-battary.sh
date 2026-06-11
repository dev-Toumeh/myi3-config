#!/bin/bash

while true; do
    battery_level=$(cat /sys/class/power_supply/BAT0/capacity)
    charging_status=$(cat /sys/class/power_supply/BAT0/status)

    if [ "$charging_status" = "Discharging" ]; then
        if [ "$battery_level" -le 15 ] && [ "$battery_level" -gt 10 ]; then
            notify-send "Battery Low" "Battery is at ${battery_level}%! Please plug in the charger."
        fi

        if [ "$battery_level" -le 10 ]; then
            systemctl suspend
        fi
    fi

    sleep 60
done
