function link()
  Err, socket = TCPCreate(false, "192.168.1.11",3316)
  if Err == 0 then
    TCPStart(socket, 0)
  end
  print("link Err:"..Err)
end  

function send(text)
  TCPWrite(socket,text, 0)
end

function data()
  Err, RecBuf = TCPRead(socket, 0, "string")
  print("read Err:"..Err)
  msg = RecBuf.buf
  print("\r".."接收数据:"..msg.."\r")
  local coordination = {}
  string.gsub(msg,'[^'..","..']+',function(w) table.insert(coordination,w) end)
  class = coordination[1]
  color = coordination[2]
  x = tonumber(coordination[3])
  y = tonumber(coordination[4])
  z = tonumber(coordination[5])
  r = tonumber(coordination[6])
  normal = coordination[7]
  local getpose = {coordinate = {x,y,z,r},user = 0,tool = 0}
  return class,color,getpose,normal
end



local Option={SpeedL=50, AccL=20, Start=10, ZLimit=70, End=50,SYNC=1}
local classname = {"aa","bb","cc"}
local classpose = {P6,P7,P8}
local ap = 0
local bp = 0

link()

while(1)do
  send("take1")
  class,color,getpose,normal = data()
  if class == "jm" then
    MovL(RelPoint(GetPose(),getpose.coordinate))
  end
  if class == "none" then
    Jump(P1)
  end
  if class ~= "none" and class ~= "jm" then
    local Offset={0,0,-70,0}
    if class == "" then
      Offset={0,0,-90,0}
    end  
    getpose = RelPoint(getpose, Offset)
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    MovJ(P1)--抓取过渡点
    Jump(getpose,Option)--关于自定义点的滑轨位置
    DO(2,1)
    Jump(P1,Option)
    if normal == "" then
      MovL(P2,"SYNC=1")
      send("take2")
      class = data()
    end
    if normal == "" or class == "" then
      posego = P3
      posego = RelPoint(posego,{-30*ap,-20*bp,0,0})
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp + 1
      end  
    end
    if 合格 then
      MovL(P4)
    end
    if 不合格 then
      MovL(P5)
    end  
    Jump(posego,Option)
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
  end
end  