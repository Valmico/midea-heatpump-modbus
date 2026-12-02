DOMAIN = "midea_heatpump_modbus_minimal"
# address, name, unit, signed, scale, device class
REGISTERS = [
    (100, "Operation frequency", "Hz", False, 1, "frequency"),
    (132, "Compressor target frequency", "Hz", False, 1, "frequency"),
    (140, "Thermal output", "W", True, 10, "power"),
    (104, "Water inlet temperature", "°C", True, 1, "temperature"),
    (105, "Water outlet temperature", "°C", True, 1, "temperature"),
    (106, "Condenser temperature", "°C", True, 1, "temperature"),
    (107, "Outdoor ambient temperature", "°C", True, 1, "temperature"),
    (110, "T1 - zone1 water temperature", "°C", True, 1, "temperature"),
    (111, "T1B - zone2 water temperature", "°C", True, 1, "temperature"),
    (129, "Load Output", None, False, 1, None),
    (250, "IBH1 Rated Power", "kW", True, 0.1, "power"),
    (251, "IBH2 Rated Power", "kW", True, 0.1, "power"),
]
BITS = [("IBH1", 0, "heat"), ("IBH2", 1, "heat"),
        ("HEAT4", 10, "heat"), ("DEFROST", 15, "running")]

