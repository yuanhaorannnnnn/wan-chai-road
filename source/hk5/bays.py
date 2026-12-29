"""Curbed service pockets. Authored occupations, not surveyed signs or routing permissions."""
# (start, end, roadside sign, inner edge)
BAYS = ((28.20,34.83,-1,3.39),(51.94,59.94,1,2.891),
        (115.25,122.52,-1,3.02),(185.12,191.54,-1,3.38),
        (207.21,215.01,-1,2.84),(235.71,242.45,1,3.031),
        (272.50,279.44,-1,2.953),(276.37,283.01,1,3.38))

def lengths(side,a,b):
    cursor=a
    for lo,hi,k,_ in BAYS:
        if side!=k or hi<=cursor or lo>=b: continue
        if lo>cursor+.035:yield cursor,lo
        cursor=max(cursor,hi)
    if b-cursor>.035:yield cursor,b

def corners(line):
    for x0,x1,k,v in BAYS:
        y = v*k
        for x,e in [(x0,1),(x1,-1)]:
            line((x,y),(x,5.07*k),.093)
            line((x,y),(x+e*.687,y),.092)
        m=(x0+x1)*.5
        if v>3.22:
            for x in (x0+(x1-x0)*.32,x0+(x1-x0)*.64):
                line((x,y),(x+.96*k,5.02*k),.064)
        else:
            line((m-.334,y),(m+.334,y),.092)

