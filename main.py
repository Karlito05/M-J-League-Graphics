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

FEATURE_RACE_GRID = [1, 15, 37, 24, 31, 77, 8]
SPRINT_RACE_GRID = [8, 77, 31, 24, 37, 15, 1]

# Race results: car numbers in finishing order (winner first). results.py shows the
# podium as cards and everyone else in a list that scrolls when it doesn't fit.
FEATURE_RACE_RESULTS = [15, 1, 37, 24, 31, 77, 8, 42, 55, 19, 56, 23]
SPRINT_RACE_RESULTS = [8, 77, 31, 1, 24, 15, 37, 55, 42, 23, 19, 56]

# Championship points after both races (order doesn't matter, it's sorted by points)
CHAMPIONSHIP_STANDINGS = {
    "Karel Lukeš": 55,
    "Lukáš Milek": 42,
    "Jakub Müller": 37,
    "Luke Kulich": 36,
    "Hynek Horký": 25,
    "Honza Jelínek": 22,
    "Richard Žáček": 18,
    "Kristián Kaňok": 12,
    "Jakub Motyka": 9,
    "Kryštof Jurda": 6,
    "Martin Kratochvíl": 4,
    "Miroslav Michna": 1,
}

# Penalty overlays (overlays.py renders one video per entry): (driver, penalty, reason).
# A driver from DRIVERS is shown by first name (full name if the first name is shared);
# anything else is shown exactly as written.
PENALTIES = [
    ("Honza Jelínek", "10s", "Irresponsible driving"),
]
