function connect()
  err, socket = TCPCreate(false, "192.168.1.8", 6000)
  print("connect err:" .. err)
  if err == 0 then 
    TCPStart(socket, 0)
  end
end

function send(text)
  TCPWrite(socket,text, 0)
end

function readdata()
  local x = 0
  local y = 0
  local z = 0
  local r = 0
  err, RecBuf = TCPRead(socket, 0, "string")
  print("read err:"..err)
  msg = RecBuf.buf
  print("\r".."接收内容"..msg.."\r")
  local coordination = {}
  string.gsub(msg,'[^'.."/"..']+',function(w) table.insert(coordination,w) end)
  
  class = coordination[1]
  color = coordination[2]
  x = coordination[3]
  y = coordination[4]
  z = coordination[5]
  r = coordination[6]
  normal =coordination[7]
  
  local P={coordinate={x,y,z,r},user=0, tool = 0}
  return  err,class,color,P,normal
end






local Option={SpeedL=50, AccL=20, Start=10, ZLimit=50, End=50,SYNC=1}
local classname = {"DO","字符"}
local classpose = {P1,P2}
connect()
while(1) do
  send("take")
  err,class,color,getpose,normal = readdata()
    --界面发送点--
    if class == "J" and color =="M" then 
      MovL(getpose)
      class = "none"
    end
    ----界面步进---
    if class =="JM" then
      local Offset={getpose.coordinate[1],getpose.coordinate[2],getpose.coordinate[3],getpose.coordinate[4]}
    	P = RelPoint(GetPose(), Offset)
   		 MovL(P)
    end
    --界面到达待机点
    if class =="D" then 
      MovL(P4)
    end
    --界面控制吸吹 
    if class == "X" then 
      DO(1,0)
      DO(2,1)
    elseif class =="C" then 
      DO(2,0)
      DO(1,1)
    elseif class == "G" then
      DO(2,0)
      DO(1,0)
    end
    
    ---视觉控制---
    --如果class不是none,并且x的坐标大于50时才执行，如果这个不多做一个判断的话就会导致发送进来步进点影响到  getpose = RelPoint(getpose, Offset)
    if class~="none" and tonumber(getpose.coordinate[1]) > 100 then    
      local Offset={0,0,-2,0}
      getpose = RelPoint(getpose, Offset)
      for i,v in ipairs(classname) do
          if v ==class then 
              topose = classpose[i]
          end
      end
      if normal == "不合格" then
        topose = P3
      end
      Jump(getpose, Option)
      DO(1,0)
      DO(2,1)
      Jump(topose, Option)
      DO(2,0)
      DO(1,1)
      Sleep(500)
      DO(1,0)
      --东西抓取完以后再再发送一下take，为了获取到class的内容，判断是否为“none”，然后回到待机点
      send("take")
      err,class = readdata()
      if class == "none" then 
        MovJ(P4)
      end
    end
  end