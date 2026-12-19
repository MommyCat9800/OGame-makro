from pynput import keyboard
from pynput.keyboard import Key, Controller as kController
import requests
import xml.etree.ElementTree as ET
import traceback
import os
import math
import pyperclip as pp
import pyautogui as pag

# here is a list of TODO's:
# line n/a -> add a building command that would work similar to the ship command
#          -> maybe sort it by category (resources/res, )
# line n/a -> add a hint feature
# line 506 -> rework copy-paste
# line 537 -> find a way to clear the terminal (not important tho)

# global variables

ANSI_COLOR = {
    "RED": "\033[31m",
    "GREEN": "\033[32m",
    "BLUE": "\x1b[34m",
    "GREY": "\033[90m",
    "ORANGE": "\x1b[38;5;215m",
    "RESET": "\033[0m",
}

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")

lastCopy = pp.paste()
command = ""
commStarted = False

kb = kController()


numpad_map = {
    96: "0",
    97: "1",
    98: "2",
    99: "3",
    100: "4",
    101: "5",
    102: "6",
    103: "7",
    104: "8",
    105: "9",
    110: ".",
}

resources = {
    "metal": 0,
    "crystal": 0,
    "deuterium": 0,
}


raw_ship_data = {
    # Civil Ships
    ("sc", "small_cargo"): [2000, 2000, 0],
    ("lc", "large_cargo"): [6000, 6000, 0],
    ("cs", "colony_ship"): [10000, 20000, 10000],
    ("re", "recycler"): [10000, 6000, 2000],
    ("ep", "espionage_probe"): [0, 1000, 0],
    ("ss", "solar_satellite"): [0, 2000, 500],
    ("pf", "pathfinder"): [8000, 15000, 8000],
    ("cw", "crawler"): [2000, 2000, 1000],
    # Combat Ships
    ("lf", "light_fighter"): [3000, 1000, 0],
    ("hf", "heavy_fighter"): [6000, 4000, 0],
    ("cr", "cruiser"): [20000, 7000, 2000],
    ("bs", "battleship"): [45000, 15000, 0],
    ("bc", "battlecruiser"): [30000, 40000, 15000],
    ("bb", "bomber"): [50000, 25000, 15000],
    ("de", "destroyer"): [60000, 50000, 15000],
    ("hs", "ds", "deathstar"): [5000000, 4000000, 1000000],
    ("rp", "reaper"): [85000, 55000, 20000],
}

raw_building_data = {
    # Resource tab
    ("metalmine", "mmine"): [60, 15, 0, 1.5],
    ("crystlamine", "cmine"): [48, 24, 0, 1.6],
    ("deuteriummine", "deutmine", "dmine"): [225, 75, 0, 1.5],
    ("solarplant", "splant"): [75, 30, 0, 1.5],
    ("metalstorrage", "mstorrage"): [1000, 0, 0, 2],
    ("crystalstorrage", "cstorrage"): [1000, 500, 0, 2],
    ("deutstorrage", "dstorrage"): [1000, 1000, 0, 2],
    ("fusion", "fusionreactor", "reactor"): [900, 360, 180, 1.8],
    # Facilities tab
    ("robo", "robotics"): [288, 86, 144, 2],
    ("shipyard", "ship"): [288, 144, 72, 2],
    ("researchlab", "research", "reslab"): [144, 288, 144, 2],
    ("alliancedepo", "alidepo", "depo"): [20000, 40000, 0, 2],
    ("missilesilo", "msilo"): [20000, 20000, 1000, 2],
    ("nano", "nanite"): [1000000, 500000, 100000, 2],
    ("terraformer", "terra"): [0, 50000, 100000, 2],
    ("spacedock", "dock"): [200, 0, 50, 5],
    ("ias", "IAS"): [90, 45, 15, 1.5],
}

# The "magic" flattening lines:
ship_data = {name: costs for names, costs in raw_ship_data.items() for name in names}
building_data = {
    name: costs for names, costs in raw_building_data.items() for name in names
}


# function definitions
def throw(text: str) -> None:
    print(f"{ANSI_COLOR["ORANGE"]}! {text} !{ANSI_COLOR['RESET']}", flush=True)


def isSet(L: list, index: int):
    try:
        L[index]
        return True
    except:
        return False


def stripNamespace(xml: ET) -> ET:
    return xml.replace(
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"', ""
    ).replace("xsi:", "")


def setName(name: str) -> None:
    with open(os.path.join(DATA, "name.txt"), "w", encoding="utf-8") as f:
        f.write(name)


def getName() -> str:
    with open(os.path.join(DATA, "name.txt"), "r", encoding="utf-8") as f:
        return f.read()


def loadXMLs() -> None:
    global players, highscore, universe, military

    players = ET.parse(DATA + "/players.xml").getroot()
    highscore = ET.parse(DATA + "/highscore.xml").getroot()
    universe = ET.parse(DATA + "/universe.xml").getroot()
    military = ET.parse(DATA + "/military.xml").getroot()


def updateXMLs(*args) -> None:
    if len(args) > 0:
        with open(os.path.join(DATA, "server.txt"), "w", encoding="utf-8") as f:
            f.write(args[0])
            server = args[0]
    else:
        with open(os.path.join(DATA, "server.txt"), "r", encoding="utf-8") as f:
            server = f.read()
    url = "https://" + server + ".ogame.gameforge.com/api/"
    xmls = (
        "universe.xml",
        "players.xml",
        "highscore.xml?category=1&type=0",
        "highscore.xml?category=1&type=3",
    )
    for i in range(len(xmls)):
        if i == 2:
            with open(os.path.join(DATA, xmls[i][:-18]), "w", encoding="utf-8") as f:
                f.write(stripNamespace(requests.get(url + xmls[i]).text))
        elif i == 3:
            with open(os.path.join(DATA, "military.xml"), "w", encoding="utf-8") as f:
                f.write(stripNamespace(requests.get(url + xmls[i]).text))
        else:
            with open(os.path.join(DATA, xmls[i]), "w", encoding="utf-8") as f:
                f.write(stripNamespace(requests.get(url + xmls[i]).text))
    loadXMLs()


def getPlayerID(pName: str) -> int:
    for p in players.findall("player"):
        if p.attrib["name"].lower() == pName.lower():
            return p.attrib["id"]
    return -1


def getPlayerHPos(pID: int, highscoreType: ET) -> int:
    for p in highscoreType.findall("player"):
        if p.attrib["id"] == pID:
            return int(p.attrib["position"])
    return -1


def getPlayerHPoints(pID: int, highscoreType: ET) -> int:
    for p in highscoreType.findall("player"):
        if p.attrib["id"] == pID:
            return int(p.attrib["score"])
    return -1


def getPlayerName(pID: int) -> str:
    for p in players.findall("player"):
        if p.get("id") == pID:
            return p.get("name")


def isActiveP(pid: int) -> bool:
    for p in players.findall("player"):  # vyfiltruje neaktivnych hracov
        if p.attrib["id"] == pid:
            if "status" not in p.attrib:
                return True
            else:
                return False


def getPlanets(hPos: int) -> list:
    unfilteredPIDs = []
    for p in highscore.findall("player"):  # hlada vsetkych hracov na vyssej priecke
        if int(p.attrib["position"]) < hPos:
            unfilteredPIDs.append(p.attrib["id"])
        else:
            break
    pIDs = []
    for p in players.findall("player"):  # vyfiltruje neaktivnych hracov
        for pid in unfilteredPIDs:
            if p.attrib["id"] == pid:
                if "status" not in p.attrib:
                    pIDs.append(pid)
                break
    planets = []
    for p in universe.findall("planet"):  # najde planety tychto hracov
        for pid in pIDs:
            if p.attrib["player"] == pid:
                planets.append(p.attrib["coords"])
                break
    return planets


def findTarget(name="") -> None:
    global military

    if name == "":
        name = getName()

    pID = getPlayerID(name)
    hPoi = int(getPlayerHPoints(pID, military))

    print("* Found players *")
    minPoints = 250000 if hPoi // 4 > 250000 else hPoi // 4
    for p in military.findall("player"):
        currId = p.get("id")
        currPoi = int(p.get("score"))
        if currPoi < hPoi and currPoi > minPoints:
            if isActiveP(currId):
                print(
                    f"|- {getPlayerHPos(currId,highscore)} {getPlayerName(currId)}: {currPoi}"
                )


def findSpot(galaxy="all", name=""):
    global highscore

    if name == "":
        name = getName()

    pID = getPlayerID(name)
    if pID == -1:
        throw("Player not found")
        return
    hPos = getPlayerHPos(pID, highscore)
    planets = getPlanets(hPos)

    planets.sort()
    sortedPlanets = {"1": [], "2": [], "3": [], "4": [], "5": [], "6": []}
    for i in planets:
        i = i.split(":")
        for g in sortedPlanets:
            if g == i[0]:
                sortedPlanets[g].append(int(i[1]))
    for g in sortedPlanets:
        sortedPlanets[g].sort()
    maxdiff = {"diff": 0, "s1": 0, "s2": 0, "g": 0}
    for g in sortedPlanets:
        prev = sortedPlanets[g][-1] - 499
        for p in sortedPlanets[g]:
            if galaxy == g or galaxy == "all":
                if p - prev > maxdiff["diff"]:
                    maxdiff["diff"] = p - prev
                    maxdiff["s1"] = prev
                    maxdiff["s2"] = p
                    maxdiff["g"] = int(g)
                prev = p
    idealSpot = maxdiff["s1"] + maxdiff["diff"] // 2
    if idealSpot > 499:
        idealSpot -= 499
    elif 0 > idealSpot:
        idealSpot += 499
    print(
        "* Found spot:", maxdiff["g"], idealSpot, ",maxDiff:", maxdiff["diff"] // 2, "*"
    )


def strToNum(num):
    try:
        return int(num.replace("k", "000").replace("h", "00"))
    except:
        return int(num)


def addRes(toAdd):
    global resources

    metal,crystal,deuterium,*rest = toAdd
    metal = strToNum(metal)
    crystal = strToNum(crystal)
    deuterium = strToNum(deuterium)

    resources["metal"] += metal
    resources["crystal"] += crystal
    resources["deuterium"] += deuterium


def subRes(toAdd):
    metal,crystal,deuterium,*rest = toAdd

    metal = "-" + metal
    crystal = "-" + crystal
    deuterium = "-" + deuterium

    addRes((metal,crystal,deuterium))


def addMult(x):
    # add *metal *kryst *deut *lvl ?currLvl
    if len(x) == 7:
        mult = float(x[6])
    else:
        mult = 2

    for i in range(1, 4):
        x[i] = strToNum(x[i])

    if len(x) > 5:
        for i in range(int(x[4]), int(x[5])):
            addRes(x)
            x[1], x[2], x[3] = (
                str(math.ceil(float(x[1]) * mult)),
                str(math.ceil(float(x[2]) * mult)),
                str(math.ceil(float(x[3]) * mult)),
            )
    else:
        for i in range(int(x[4])):
            addRes(x)
            x[1], x[2], x[3] = (
                str(math.ceil(float(x[1]) * mult)),
                str(math.ceil(float(x[2]) * mult)),
                str(math.ceil(float(x[3]) * mult)),
            )


def returnRes(amounts):
    enough = ""
    for i in amounts:
        if amounts[i] < 0:
            amounts[i] = 0
            enough += f", {i}"
        kb.type(str(amounts[i]))
        kb.press(Key.tab)

    print("* Resources inputted *")
    for i in amounts:
        print(f"|- {i}: {amounts[i]}")
    if len(enough) != 0:
        print(f"|\n|- There was enough of {enough[2::]}")


def help(*args):
    funkcie = {
        "help/h/?": {"info": "returns info ", "arguments": "?function"},
        "pos": {
            "info": "formats arguments into clickable coordinate format",
            "arguments": "*galaxy *system *planet",
        },
        "update/updt": {
            "info": "updates xml files for server in server.txt or updates both the server.txt and the xmls",
            "arguments": "?server",
        },
        "find/findspot": {
            "info": "finds the furthest away spot from active players on higher spots in highscores in all or inputted galaxy",
            "arguments": "?galaxy",
        },
        "target": {
            "info": "shows a list of player with military power lower than you but higher than 1/4 (or if 1/4 is > 250k then higher than 250k)",
            "arguments": "None",
        },
        "+/-": {
            "info": "adds or subtracts inputted amount of resources into buffer",
            "arguments": "*metal *crystal *deuterium",
        },
        "add": {
            "info": "adds multiple levels of resources into buffer",
            "arguments": "*metal *crystal *deuterium *currLvl ?nextLvl ?multiplier",
        },
        "ship": {
            "info": "adds resources needed for a specific amount of certain ship type (to see all the shiptypes type 'shiplist')",
            "arguments": "*shiptype *amount",
        },
        "retres": {
            "info": "returns resources from buffer and autofills them into cargobays slots and resets the buffer",
            "arguments": "?reset(0/1)",
        },
        "moonset/mset": {
            "info": "just like retres but returns the resources needed to upgrade moonbase to lvl 6, robotics to lvl 10, sensors & jumpgate to lvl 1"
        },
        "planetset/pset": {
            "info": "just like retres but returns the resources needed to setup a planet based on the '*tier' argument",
            "arguments": "*tier",
        },
    }
    if len(args) == 0:
        print("* functions implemented so far:  *")
        for i in funkcie:
            print("|-", i)
    elif len(args) > 0:
        if args[0] in ("update", "updt"):
            funkcia = "update/updt"
        elif args[0] in ("find", "findspot"):
            funkcia = "find/findspot"
        elif args[0] in ("+", "-"):
            funkcia = "+/-"
        elif args[0] in ("help", "h", "?"):
            funkcia = "help/h/?"
        elif args[0] in ("pset", "planetset"):
            funkcia = "planetset/pset"
        elif args[0] in ("mset", "moonset"):
            funkcia = "moonset/mset"
        else:
            funkcia = args[0]

        if funkcia in funkcie:
            print("* Documentation for ", funkcia, "function")
            print("|- info -", funkcie[funkcia]["info"])
            if "arguments" in funkcie[funkcia]:
                print("|- args -", funkcie[funkcia]["arguments"])
            print(f"{ANSI_COLOR["GREY"]}\n* ?argument == optional argument *")
            print(f"* *argument == required argument *{ANSI_COLOR["RESET"]}")


def ship(x):
    x = list(x[1:])
    for i in range(1, 4):
        x.insert(i, ship_data[x[0]][i - 1])
    x[4] = int(x[4].replace("k", "000"))
    for i in range(1, 4):
        x[i] = x[i] * x[4]
    addRes(x)


def shiplist():
    for i in raw_ship_data:
        print("|- ", end="")
        ship_count = len(i)
        for z in range(ship_count):
            print(i[z], end="")
            if z != ship_count - 1:
                print(", ", end="")
            else:
                print()


def funCall(command, dlzka):
    global resources
    commandName, *args = command

    for i in range(0, dlzka):
        kb.press(Key.backspace)
        kb.release(Key.backspace)
    if commandName == "pos":
        galaxy, system, planet, *rest = args
        print(rest)
        kb.type(f"[coordinates]{galaxy}:{system}:{planet}[/coordinates]")
    elif commandName in ("update", "updt"):
        try:
            updateXMLs(command[1])
        except:
            updateXMLs()
        for i in range(dlzka):
            print("\b \b", end="", flush=True)
        print("* XMLs updated *")
    elif commandName in ("find", "findspot"):
        try:
            galaxy, *rest = args
            findSpot(galaxy)
        except:
            findSpot()
    elif commandName == "+":
        addRes(args)
    elif commandName == "-":
        subRes(args)
    elif commandName == "retres":
        returnRes(resources)
        reset = 1 if not isSet(command, 1) else command[1]
        if reset == 1:
            resources = {
                "metal": 0,
                "crystal": 0,
                "deuterium": 0,
            }
    elif commandName == "add":
        addMult(command)
    # elif x[0] == "sub":
    #     subMult(x)
    elif commandName == "moonset" or commandName == "mset":
        forMoon = {"metal": 3689200, "crystal": 6682760, "deuterium": 3484600}
        returnRes(forMoon)
        print("* lvl 10 robotics, lvl 6 moonbase, lvl 1 phalanx & jumpgate *")
    elif commandName == "planetset" or commandName == "pset":
        if command[1] == "1":
            forPlanet = {
                "metal": 5386813,
                "crystal": 2091839,
                "deuterium": 0,
            }  # need to add robotics and lvl 2 nano
            message = f"* lvl 10 mines, lvl 5 storrage, lvl 24 solar, lvl 10 robotics, lvl 2 nano *\n{ANSI_COLOR['ORANGE']}! robotics and nano not added yet !{ANSI_COLOR['RESET']}"
        elif command[1] == "2":
            forPlanet = {"metal": 0, "crystal": 0, "deuterium": 0}
            message = f"* lvl 20 mines, lvl 12 robotics, lvl 4 nano, lvl 10 research, lvl 10 shipyard *\n{ANSI_COLOR['ORANGE']}! not added yet !{ANSI_COLOR['RESET']}"
        returnRes(forPlanet)
        print(message)
    elif commandName == "help" or commandName == "h" or commandName == "?":
        if len(command) > 1:
            help(command[1])
        else:
            help()
    elif commandName == "ship":
        ship(command)
    elif commandName == "target":
        findTarget()
    elif commandName == "shiplist":
        shiplist()


def decode():
    global command, commStarted, lastCopy
    print()
    length = len(command)
    command = command.strip("\\").split(" ")
    funCall(command, length)
    command = ""
    lastCopy = ""


def onPress(key):
    global command, commStarted, lastCopy
    try:
        if key.char == "\\" or key.char == "&":
            command += "\\"
            if not commStarted:
                commStarted = True
            else:
                decode()
                commStarted = False
        elif commStarted and key.vk in numpad_map:
            command += numpad_map[key.vk]
            print(numpad_map[key.vk], end="", flush=True)
        # TODO rework paste from clipboard to wait for a word "paste"
        # after the word "paste" was detected proceed with rewriting it as the last thing in clipboard
        elif str(key) == "'\\x03'":
            counter = 0
            while True:
                counter += 1
                if lastCopy != pp.paste():
                    lastCopy = pp.paste()
                    clipboard = pp.paste().replace(",", "")
                    print(clipboard, end="", flush=True)
                    command += clipboard
                    break
                if counter == 10000:
                    break
        elif commStarted:
            command += key.char
            print(key.char, end="", flush=True)
    except AttributeError:
        if commStarted:
            if str(key) == "Key.space":
                command += " "
                print(" ", end="", flush=True)
            elif str(key) == "Key.enter":
                command += "\\"
                decode()
                commStarted = False
            elif str(key) == "Key.backspace":
                if command[-1] == "\\":
                    commStarted = False
                command = command[:-1]
                print("\b \b", end="", flush=True)
            # TODO: find a way to clear the terminal... this one does not work
            # elif str(key) == "Key.insert":
            #     os.system("cls")
            #     print("* TextCommands running *")


# makro init
print(f"{ANSI_COLOR["RED"]}* TextCommands initiating *{ANSI_COLOR["RESET"]}")
try:
    with open(os.path.join(DATA, "server.txt"), "r", encoding="utf-8") as fr:
        server = fr.read()
    loadXMLs()
except:
    print(
        f"{ANSI_COLOR['GREY']}https://{ANSI_COLOR['BLUE']}s279-en{ANSI_COLOR['GREY']}.ogame.gameforge.com/game/index.php?page=ingame&component=overview{ANSI_COLOR["RESET"]}"
    )
    server = input(
        f"Please input {ANSI_COLOR['ORANGE']}YOUR{ANSI_COLOR['RESET']} 'server string' (blue part in printout above): {ANSI_COLOR['GREY']}"
    )
    playerName = input(
        f"{ANSI_COLOR['RESET']}Please input {ANSI_COLOR['ORANGE']}YOUR INGAME{ANSI_COLOR['RESET']} name: {ANSI_COLOR['GREY']}"
    )
    os.makedirs(DATA, exist_ok=True)
    setName(playerName)
    updateXMLs(server)
print(f"{ANSI_COLOR["GREEN"]}* TextCommands running *{ANSI_COLOR["RESET"]}", flush=True)


# main code
try:
    with keyboard.Listener(on_press=onPress) as listener:
        listener.join()

except Exception:
    print("\nProgram crashed with error:")
    traceback.print_exc()

finally:
    input("\nPress ENTER to quit...")
