function link()  
  err, socket = TCPCreate(false, "192.168.1.11",3316)
  print("link err"..err)  
  if err == 0 then    
    TCPStart(socket, 0)  
  end
end
function send (text)  
  TCPWrite(socket, text, 0)
end

function data()
	err, RecBuf = TCPRead(socket, 0, "string")  
	print("read err"..err)  
	msg = RecBuf.buf  
	print ("\r".."接收内容"..msg.."\r")
	local coordination = {}  
	string.gsub(msg,'[^'..","..']+',function(w) table.insert(coordination,w)end)
	class = coordination[1]  
	color = coordination[2]  
	x = coordination[3]  
	y = coordination[4]  
	z = coordination[5]  
	r = coordination[6]  
	normal = coordination[7]  
	local getpose ={coordinate={x,y,z,r},user=0, tool = 0}
	return err,class,color,getpose,normal
end







local Option={SpeedL=50, AccL=20, Start=10, ZLimit=50, End=50,SYNC=1}
local classname = {}
local classpose = {}
local ap = 0
local bp = 0
link()

while(1)do
  send("take")
  err,class,color,getpose,normal = data()
  if class == "J" and color == "M" then
    MovL(getpose)
    class = "none"
  end
  if class == "JM" then
    local Offset=getpose.coordinate
    P = RelPoint(GetPose(), Offset)
    MovL(P)
  end
  if class == "D" then
    MovL(P1)
  end
  if class == "" then
    class = "none"
  end
  if class ~= "none" and tonumber(getpose.coordinate[1])>100 then
    local Offset={0,0,-101,0}
    if class == ""
      Offset={0,0,-70,0}
    end  
    getpose = RelPoint(getpose, Offset)
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    if normal == "不合格" then
      posego = P2
      local Offset={-30*ap,-20*bp,0,0}
      posego = RelPoint(posego, Offset)
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp + 1
      end
    end
    Jump(getpose,Option)
    DO(1,0)
    DO(2,1)
    Jump(posego,Option)
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
    send("take")
    err,class = data()
    if class == "none" then
      MovL(P1)
    end
  end
end