DRIVERS = [
    "Karel Lukeš",
    "Lukáš Milek",
    "Jakub Müller",
    "Luke Kulich",
    "Hynek Horký",
    "Honza Jelínek",
    "Richard Žáček",
    "Kristián Kaňok",
    "Jakub Motyka",
    "Kryštof Jurda",
    "Martin Kratochvíl",
    "Miroslav Michna",
]

DRIVER_NUMS_DISPLAY = {
    "Karel Lukeš": "1",
    "Lukáš Milek": "15",
    "Jakub Müller": "37",
    "Luke Kulich": "24",
    "Hynek Horký": "31",
    "Honza Jelínek": "77",
    "Richard Žáček": "08",
    "Kristián Kaňok": "42",
    "Jakub Motyka": "55",
    "Kryštof Jurda": "19",
    "Martin Kratochvíl": "56",
    "Miroslav Michna": "23",
}

DRIVER_NUMS = {
    "Karel Lukeš": 1,
    "Lukáš Milek": 15,
    "Jakub Müller": 37,
    "Luke Kulich": 24,
    "Hynek Horký": 31,
    "Honza Jelínek": 77,
    "Richard Žáček": 8,
    "Kristián Kaňok": 42,
    "Jakub Motyka": 55,
    "Kryštof Jurda": 19,
    "Martin Kratochvíl": 56,
    "Miroslav Michna": 23,
}

TEAMS = {
    "Karel Lukeš": "Helios Racing",
    "Lukáš Milek": "Starr Racing",
    "Jakub Müller": "Monster Energy Racing",
    "Luke Kulich": "Team K-Tech",
    "Hynek Horký": "Helios Racing",
    "Honza Jelínek": "Starr Racing",
    "Richard Žáček": "Team K-Tech",
    "Kristián Kaňok": "Zenith Motorsport",
    "Jakub Motyka": "Pinnacle Motorsport",
    "Kryštof Jurda": "Pinnacle Motorsport",
    "Martin Kratochvíl": "Monster Energy Racing",
    "Miroslav Michna": "Zenith Motorsport",
}

CAR_MODEL = "Tatuus F4-T421"


RACE = {"track": "Autodrom Most", "season": 6, "races": [3, 4]}

FEATURE_RACE_GRID = [1, 15, 24, 31, 8, 42, 37, 55, 56, 19]
SPRINT_RACE_GRID = [19, 31, 56, 55, 8, 24, 37, 15, 1, 42]

# Race results: car numbers in finishing order (winner first). results.py shows the
# podium as cards and everyone else in a list that scrolls when it doesn't fit.
FEATURE_RACE_RESULTS = [1, 15, 37, 24, 8, 55, 56, 31, 19, 42]
SPRINT_RACE_RESULTS = [1, 8, 42, 31, 37, 55, 19, 15, 56, 24]

# Championship points after both races (order doesn't matter, it's sorted by points)
CHAMPIONSHIP_STANDINGS = {
    "Karel Lukeš": 24,
    "Lukáš Milek": 11,
    "Jakub Müller": 8,
    "Luke Kulich": 10,
    "Hynek Horký": 3,
    "Honza Jelínek": 0,
    "Richard Žáček": 4,
    "Kristián Kaňok": 2,
    "Jakub Motyka": 0,
    "Kryštof Jurda": 0,
    "Martin Kratochvíl": 0,
    "Miroslav Michna": 0,
}

# Penalty overlays (overlays.py renders one video per entry): (driver, penalty, reason).
# A driver from DRIVERS is shown by first name (full name if the first name is shared);
# anything else is shown exactly as written.
PENALTIES = [
    ("Karel Lukeš", "10s", "Causing a collision"),
    ("Lukáš Milek", "10s", "Unsafe rejoin"),
    ("Hynek Horký", "30s", "Speeding in the pit lane"),
]
