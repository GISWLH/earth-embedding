"""Hand-placed pixel sprites shared by the banner, diagrams and figures."""

# Characters map to palette names through each sprite's key; '.' is transparent.

SATELLITE_BIG = [
    "..............#..............",
    ".............#o#.............",
    "..............#..............",
    "###########..###..###########",
    "#LLL#LLL#P#..#w#..#LLL#LLL#P#",
    "#LPP#LPP#P####m####LPP#LPP#P#",
    "###########..#m#..###########",
    "#LPP#PPP#p####M####LPP#PPP#p#",
    "#PPp#PPp#p#..#M#..#PPp#PPp#p#",
    "###########..#d#..###########",
    ".............###.............",
]
SATELLITE_KEY = {
    "#": "spriteline", "o": "orange2", "L": "panel2", "P": "panel1", "p": "panel0", "w": "metal3",
    "m": "metal2", "M": "metal1", "d": "metal0",
}
SPARK = [
    "..#..",
    "..#..",
    "##o##",
    "..#..",
    "..#..",
]
SPARK_SMALL = [
    ".#.",
    "#o#",
    ".#.",
]

# 11 x 11 icons -------------------------------------------------------------
ICON_IMAGE = [
    "###########",
    "#GGGG#SSSS#",
    "#GGgg#SSss#",
    "#GGgg#SSss#",
    "#bbbbbbbbb#",
    "#BBBBBBBBB#",
    "#yyy#LLLLL#",
    "#yyy#LLlll#",
    "#YYY#LLlll#",
    "#YYY#LLlll#",
    "###########",
]
ICON_IMAGE_KEY = {
    "#": "ink", "g": "land1", "G": "land2", "s": "sand1", "S": "sand2", "b": "sea3", "B": "sea2",
    "y": "gold1", "Y": "gold0", "L": "land3", "l": "land2",
}
ICON_PIN = [
    "...#####...",
    "..#OOOOO#..",
    ".#OOOOOOo#.",
    ".#OOwwwOo#.",
    ".#OOwwwOo#.",
    ".#OOOOOoo#.",
    "..#OOOoo#..",
    "...#Ooo#...",
    "....#o#....",
    ".....#.....",
    "...........",
]
ICON_PIN_KEY = {"#": "ink", "O": "orange2", "o": "orange1", "w": "glint"}
ICON_STACK = [
    "....#######",
    "....#bbbbb#",
    "..#######b#",
    "..#ttttt#b#",
    "#######t#b#",
    "#aAaAa#t###",
    "#AaAaA#t#..",
    "#aAaAa###..",
    "#AaAaA#....",
    "#######....",
    "...........",
]
ICON_STACK_KEY = {"#": "ink", "b": "berry2", "t": "teal4", "a": "teal2", "A": "teal3"}
ICON_MAP = [
    "###########",
    "#GG#TTT#GG#",
    "#GG#TTT#gG#",
    "#Gg#TOO#gg#",
    "#OO#OTT#gg#",
    "#GO#TTT#OO#",
    "#GO#TTT#OG#",
    "#GG#OOT#OG#",
    "#gG#TOO#Gg#",
    "#gg#TTT#GG#",
    "###########",
]
ICON_MAP_KEY = {"#": "ink", "G": "land3", "g": "land2", "T": "sea4", "O": "orange1"}
ICON_SEARCH = [
    "..#####....",
    ".#wwwww#...",
    "#wwrwwww#..",
    "#wrrwbbw#..",
    "#wwwwbbw#..",
    "#wggwwww#..",
    ".#wwwwww#..",
    "..######M#.",
    ".......#MM#",
    "........#M#",
    ".........#.",
]
ICON_SEARCH_KEY = {
    "#": "ink", "w": "card", "r": "orange1", "b": "sky1", "g": "land2", "M": "metal1",
}
ICON_LEARN = [
    "#####.#####",
    "#ttt#.#ooo#",
    "#tTt#.#oOo#",
    "#ttt#.#ooo#",
    "#####.#####",
    "...........",
    "#####.#####",
    "#bbb#.#yyy#",
    "#bBb#.#yYy#",
    "#bbb#.#yyy#",
    "#####.#####",
]
ICON_LEARN_KEY = {
    "#": "ink", "t": "land2", "T": "land3", "o": "orange1", "O": "orange2", "b": "sea2",
    "B": "sea3", "y": "gold1", "Y": "gold2",
}
ICON_GRIDCELLS = [
    "##########.",
    "#aa#bb#cc#.",
    "#aa#bb#cc#.",
    "##########.",
    "#dd#ee#ff#.",
    "#dd#ee#ff#.",
    "##########.",
    "#gg#hh#ii#.",
    "#gg#hh#ii#.",
    "##########.",
    "...........",
]
ICON_GRIDCELLS_KEY = {
    "#": "ink", "a": "teal2", "b": "teal4", "c": "orange1", "d": "berry2", "e": "teal1",
    "f": "gold1", "g": "teal3", "h": "orange2", "i": "teal2",
}
ICON_TABLE = [
    "##########.",
    "#hhhhh#hh#.",
    "##########.",
    "#ww#ww#oo#.",
    "##########.",
    "#ww#ww#gg#.",
    "##########.",
    "#ww#ww#bb#.",
    "##########.",
    "...........",
    "...........",
]
ICON_TABLE_KEY = {"#": "ink", "h": "teal2", "w": "card", "o": "orange1", "g": "land2", "b": "sea2"}
ICON_SPLIT = [
    "###########",
    "#ttt#/#ooo#",
    "#ttt#.#ooo#",
    "#ttt#/#ooo#",
    "#ttt#.#ooo#",
    "#ttt#/#ooo#",
    "#ttt#.#ooo#",
    "#ttt#/#ooo#",
    "#ttt#.#ooo#",
    "#ttt#/#ooo#",
    "###########",
]
ICON_SPLIT_KEY = {"#": "ink", "t": "teal3", "o": "orange2", "/": "faint", ".": "card"}
ICON_LINEAR = [
    "###########",
    "#ww.wwwww/#",
    "#wbwbwww/w#",
    "#wwwwww/wo#",
    "#wbwww/wwo#",
    "#wwbw/wowo#",
    "#wbw/wwwww#",
    "#ww/wwowow#",
    "#w/wwwwwww#",
    "#/wwwwwwww#",
    "###########",
]
ICON_LINEAR_KEY = {"#": "ink", "w": "card", ".": "card", "b": "sea2", "o": "orange1", "/": "teal2"}
ICON_CHART = [
    "........###",
    "........#g#",
    "....###.#g#",
    "....#t#.#g#",
    "###.#t#.#g#",
    "#o#.#t#.#g#",
    "#o#.#t#.#g#",
    "#o#.#t#.#g#",
    "#o#.#t#.#g#",
    "###########",
    "...........",
]
ICON_CHART_KEY = {"#": "ink", "o": "orange1", "t": "teal3", "g": "land2"}
ICON_REGION = [
    "#.#.#.#.#.#",
    "...........",
    "#...###...#",
    "...#OOO#...",
    "#..#OwO#..#",
    "...#OOO#...",
    "#...#O#...#",
    ".....#.....",
    "#.........#",
    "...........",
    "#.#.#.#.#.#",
]
ICON_REGION_KEY = {"#": "ink", "O": "orange2", "w": "glint"}

# connectors ---------------------------------------------------------------
ARROW_HEAD_R = [
    "#..",
    "##.",
    "###",
    "##.",
    "#..",
]
ARROW_HEAD_D = [
    "#####",
    ".###.",
    "..#..",
]
