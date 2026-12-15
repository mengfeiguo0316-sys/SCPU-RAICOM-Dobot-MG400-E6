local P = {coordinate = {0,0,0,0},uesr = 0,tool = 0}


local Option={SpeedL=50, AccL=20, Start=10, ZLimit=80, End=50}
Jump(P)



 	local Offset={10,10,10,0}
RelPoint(P, Offset)


local Option={SpeedE=50, AccE=50, SYNC=1}
MovJExt(20, Option)