"""R5 photo book and saved cameras. The dictionary order is the viewing order."""
PLATES={
    "wake":"克街站前",
    "coffeehouse":"新都冰室",
    "delivery":"速遞電單車",
    "flower":"小滿花舍",
    "freight":"港島鮮果",
    "bays":"錦華大樓",
    "grille":"樓上的日常",
    "gilded":"燈下早茶",
    "teashop":"檐下",
    "meter":"紅的士",
    "crossing":"轉角新光",
    "lunch":"沿街招牌",
    "paper":"外牆維修",
    "citrus":"順景果欄",
    "clocks":"太平鐘錶",
    "far":"天樂里",
}

def names():
    from .edition import TITLES
    from .takes import labels
    selection={**PLATES,"forward":"停靠的士","clear":"同機位移車",**TITLES}
    for key,title in labels().items():selection.setdefault(key,title)
    return selection

if __name__=="__main__":print(" ".join(PLATES))

