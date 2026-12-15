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



local classname = {"aa","bb","ccc","dd"}
local classpose = {P4,P5,P6,P7}
local errpose = {P8,P9,P10,P11}
local ap = 0
local bp = 0

link()

while(1)do
  send("take1")
  class,color,getpose,normal = data()
  -- 界面控制机械臂
  if class == "JM" then
    MovL(RelPoint(GetPose(),getpose.coordinate),"SYNC=1")
  end
  --待机点
  if class == "none" then
    MovJ(P1,"SYNC=1")
    MovJExt(抓取点, { SpeedE = 200,AccE = 200,SYNC = 1})
  end
  --主程序
  if class ~= "none" and class ~= "jm" then
    --设置物块高度
    local Offset={0,0,-70,0}
    if class == "bb" then --物块名称判断
      Offset={0,0,-60,0}
    end  
    if string.len(class) == 3 then --字符串长度判断
      Offset={0,0,-90,0}
    end  
    if string.sub(class, 1, 1) == "d" then --字符串首字符判断
      Offset={0,0,-110,0}
    end  
    getpose = RelPoint(getpose, Offset)
    -- 分配合格装配点
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    -- 抓取物块
    MovJExt(抓取点, { SpeedE = 200,AccE = 200,SYNC = 1})
    MovJ(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    MovL(getpose,"SYNC=1")
    DO(2,1)
    MovL(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    -- 移动到第二识别点
    if normal == "ok" then
      --MovJExt(识别点, { SpeedE = 200,AccE = 200,SYNC = 1})
      MovL(P2,"SYNC=1")
      Sleep(1000)
      send("take2")
      class = data()
    end
    -- 常规不合格装配（装配在一起）
    if (normal == "ff" and string.sub(class, 1, 1) ~= "a")or class == "ff" then 
      posego = P3
      posego = RelPoint(posego,{-30*ap,-20*bp,0,0})
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp + 1
      end  
      --MovJExt(不合格装配点, { SpeedE = 200,AccE = 200,SYNC = 1})
    end
    -- 非常规不合格装配（分别装配到指定地点）
    if (normal == "ff" and string.sub(class, 1, 1) ~= "a")or class == "ff" then 
      for i,v in ipairs(classpose)do
        if v == posego then
          posego = errpose[i]
        end
      end
      --MovJExt(不合格装配点, { SpeedE = 200,AccE = 200,SYNC = 1})
    end  
    --合格点滑轨
    if class == "ok" or (class == "aa" and normal == "ff") then
      MovJExt(合格装配点, { SpeedE = 200,AccE = 200,SYNC = 1})
    end  
    --装配
    MovJ(RelPoint(posego,{0,0,100,0}),"SYNC=1")
    MovL(posego,"SYNC=1")
    DO(2,0)
    DO(1,1)
    Sleep(300)
    DO(1,0)
    MovL(RelPoint(posego,{0,0,100,0}),"SYNC=1") 
  end
end  