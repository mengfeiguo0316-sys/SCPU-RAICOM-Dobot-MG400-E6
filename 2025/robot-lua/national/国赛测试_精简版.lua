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



local classname = {"aa","bb","cc"}
local classpose = {P4,P5,P6}

link()

while(1)do
  send("take1")
  class,color,getpose,normal = data()
  if class == "JM" then
    MovL(RelPoint(GetPose(),getpose.coordinate),"SYNC=1")
  end
	if class == "aa" and color == "bb" then
    class = "none" 
  end
  if class == "none" then
    MovJ(P1,"SYNC=1")
    MovJExt(抓取点, { SpeedE = 200,AccE = 200,SYNC = 1})
  end  
  if class ~= "none" and class ~= "jm" then
    local Offset={0,0,-70,0} -- string.len()判断字符长度，string.sub(字符串名,开始位，截止位)判断第几个字符 
    getpose = RelPoint(getpose, Offset)
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    MovJExt(抓取点, { SpeedE = 200,AccE = 200,SYNC = 1})
    MovJ(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    MovL(getpose,"SYNC=1")
    DO(2,1)
    MovL(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    if normal == "ok" then
      --MovJExt(识别点, { SpeedE = 200,AccE = 200,SYNC = 1})
      MovL(P2,"SYNC=1")
      send("take2")
      Sleep(1000)
      class = data()
    end
    if normal == "ff" or class == "ff" then 
      posego = P3 
    end  
    MovJExt(装配点, { SpeedE = 200,AccE = 200,SYNC = 1})
    MovJ(RelPoint(posego,{0,0,100,0}),"SYNC=1")
    MovL(posego,"SYNC=1")
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
    MovL(RelPoint(posego,{0,0,100,0}),"SYNC=1") 
  end
end