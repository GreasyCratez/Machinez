"""faces.py - the eight faces of the MACHINE page: colours, materials and key shapes, each after a classic drum machine.
Lookalikes only: no maker's name, model number or logo is on any of them."""

W, K = (236, 232, 222), (24, 22, 22)


def face(panel, ink, soft, accent, keys, **k):
    d = dict(panel=panel, ink=ink, soft=soft, accent=accent, tab=accent, tabink=W, keys=keys, texture="matte", cheek="black", header=None, headink=None,
             skirt=(26, 25, 27), cap=(20, 19, 21), collar=(158, 152, 140), glass=(10, 8, 7), button=(58, 56, 56), bink=W, dice=accent, dink=W, shape="key",
             keyink=K, rough=.72, line=None, stripes=None)
    d.update(k)
    return d


def rep(*groups):
    return [c for c, n in groups for _ in range(n)]


FACES = {
    # charcoal, a sunset of sixteen keys
    "Eight": face((56, 55, 58), (240, 236, 226), (186, 180, 170), (226, 96, 36), rep(((200, 44, 34), 4), ((232, 112, 34), 4), ((248, 204, 60), 4), ((240, 232, 212), 4)),
                  line=(226, 96, 36), glass=(20, 6, 4), collar=(196, 190, 178), dice=(200, 44, 34), button=(226, 220, 204), bink=K, cheek="black"),
    # pale grey with an orange line
    "Nine": face((214, 212, 204), (44, 42, 44), (104, 100, 98), (232, 112, 34), rep(((236, 234, 226), 16)), line=(232, 112, 34), glass=(24, 8, 4), cheek="grey",
                 button=(70, 68, 70), dice=(232, 112, 34), dink=K, tab=(70, 68, 70)),
    # silver and small
    "Six": face((190, 192, 194), (30, 30, 34), (84, 86, 92), (196, 40, 40), rep(((222, 224, 226), 16)), texture="brushed", rough=.52, header=(30, 30, 34), headink=(226, 228, 230),
                tab=(30, 30, 34), glass=(20, 6, 6), cheek="black", button=(44, 44, 48), dice=(196, 40, 40), collar=(214, 214, 216)),
    # two greys, orange print
    "Seven": face((112, 114, 118), (244, 240, 230), (206, 204, 198), (238, 122, 40), rep(((214, 212, 204), 4), ((168, 168, 168), 4), ((214, 212, 204), 4), ((168, 168, 168), 4)),
                  header=(52, 53, 57), headink=(238, 122, 40), tab=(52, 53, 57), tabink=(248, 150, 70), glass=(22, 30, 20), cheek="black", button=(52, 53, 57), dice=(238, 122, 40), dink=K),
    # the same machine on holiday
    "Latin": face((118, 126, 130), (244, 244, 236), (212, 218, 216), (30, 168, 172), rep(((38, 176, 178), 4), ((226, 228, 220), 4), ((64, 116, 190), 4), ((226, 228, 220), 4)),
                  header=(34, 52, 64), headink=(96, 214, 210), tab=(34, 52, 64), tabink=(120, 226, 220), glass=(8, 28, 30), cheek="black", button=(34, 52, 64), dice=(30, 168, 172), dink=K),
    # a walnut cabinet and boiled sweets
    "Lounge": face((34, 31, 30), (240, 226, 196), (190, 174, 146), (214, 168, 84), rep(((236, 206, 108), 4), ((226, 122, 96), 4), ((142, 184, 200), 4), ((236, 228, 208), 4)),
                   cheek="walnut", header="walnut", headink=(248, 232, 198), tab=(214, 168, 84), tabink=K, glass=(26, 14, 4), collar=(206, 170, 106), button=(236, 228, 208), bink=K,
                   dice=(226, 122, 96), dink=K, skirt=(40, 30, 24)),
    # deep petrol, sky, orange and milk: the one with a clap button everybody wanted
    "Combo": face((34, 48, 58), (238, 240, 234), (164, 182, 190), (244, 150, 52), rep(((236, 236, 228), 4), ((98, 176, 214), 4), ((240, 142, 48), 4), ((98, 176, 214), 4)),
                  header=(18, 26, 32), headink=(122, 198, 232), tab=(98, 176, 214), tabink=K, glass=(8, 22, 30), cheek="grey", button=(236, 236, 228), bink=K,
                  dice=(240, 142, 48), dink=K, collar=(180, 196, 204)),
    # brushed graphite, small grey keys, a green window
    "Pocket": face((84, 88, 92), (244, 246, 240), (194, 200, 200), (170, 206, 96), rep(((206, 208, 204), 4), ((64, 68, 72), 4), ((206, 208, 204), 4), ((170, 206, 96), 4)), texture="brushed", rough=.5,
                   header=(202, 204, 202), headink=(36, 40, 42), tab=(36, 40, 42), tabink=(190, 224, 118), glass=(22, 34, 12), cheek="black", button=(36, 40, 42),
                   dice=(170, 206, 96), dink=K, collar=(206, 208, 206)),
}
NAMES = list(FACES)
TAG = {"Eight": "deep and round", "Nine": "made for the floor", "Six": "small and silver", "Seven": "grey and punchy", "Latin": "sun and skins",
       "Lounge": "Sunday best", "Combo": "squares and a big clap", "Pocket": "fits in a coat"}
