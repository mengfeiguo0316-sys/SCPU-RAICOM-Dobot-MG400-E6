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






local Option={SpeedL=50, AccL=20, Start=10, ZLimit=50, End=50,SYNC=1}
local classname = {"",""}
local classpose = {P1,P2}
local ap = 0
local bp = 0

link()

while(1)do
  send("take1")
  err,class,color,getpose,normal = data()
  --识别但是不抓取
  if class == " " then
    class = "none"
  end  
  --识别且抓取
  if class ~= "none" then
    --偏移,设置高度
    local Offset={0,0,0,0}
    if class == "" then
      Offset={0,0,0,0}
    end  
    getpose = RelPoint(getpose, Offset)
    --抓取物块
    Jump(getpose,Option)
    DO(1,0)
    DO(2,1)
    --分配存点
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    --运动到第二个识别点
    if 什么条件 then
      Jump(P3,Option)
      --触发拍照
      send("take2")
      err,class = data()
    end
    if normal == "不合格" or class == "不合格" then
      posego = P2
      local Offset={-30*ap,-20*bp,0,0}
      posego = RelPoint(posego, Offset)
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp +1
      end
    end
    --装配
    Jump(posego,Option)
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
  else
    MovJ(P1)
  end
end  