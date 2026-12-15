function link()
  err, socket = TCPCreate(false, "192.168.1.11",3316)
  if err == 0 then
    TCPStart(socket, 0)
  end
  print("link err:"..err)
end  

function send(text)
  TCPWrite(socket,text, 0)
end

function data()
  err, RecBuf = TCPRead(socket, 0, "string")
  print("read err:"..err)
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
  return err,class,color,getpose,normal
end



local classname = {"1","2"}
local classpose = {P3,P4}
local ap = 0
local bp = 0

link()

while(1)do
  send("take1")
  err,class,color,getpose,normal = data()
  --识别但是不抓取
  if class == "3" then 
    class = "none"  
  end  
  --界面控制机械臂寸动
  if class == "JM" then
    P = RelPoint(GetPose(),getpose.coordinate)
    MovL(P)
  end
  --待机点
  if class == "none" then
    MovJ(P1)
  end  
  --识别且抓取
  if class ~= "none" and class ~= "JM" then
    --偏移,设置高度
    local Offset={0,0,-75,0}
    if class == "2" then
      Offset={0,0,-90,0}
    end  
    getpose = RelPoint(getpose, Offset)
    --抓取物块
    MovJ(RelPoint(getpose,{0,0,40,0}),"SYNC=1")
    MovL(getpose,"SYNC=1")
    DO(2,1)
    MovL(RelPoint(getpose,{0,0,40,0}),"SYNC=1")
    --分配存点
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    --运动到第二个识别点
    if class == "2" then
      MovL(P3,"SYNC=1")
      send("take2")
      err,class = data()
    end
    if normal == "不合格" or class == "不合格" then`
      posego = P2
      posego = RelPoint(posego,{-30*ap,-20*bp,0,0})
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp +1
      end
    end
    --装配
    MovJ(RelPoint(posego,{0,0,40,0}),"SYNC=1")
    MovL(posego,"SYNC=1")
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
    MovL(RelPoint(posego,{0,0,40,0}),"SYNC=1")
  end
end