function link()
  Err, socket = TCPCreate(false, "192.168.1.36",3316)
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


"WIFI","CHIP","Square","GPS"
--P1机械臂待机点  P2相机位置2 P3垃圾点
local classname = {"aa","bb","ccc","dd"}
local classpose = {P4,P5,P6,P7}
local ap = 0
local bp = 0

link()

--MovJExt(4, { SpeedE = 200,AccE = 200,SYNC = 1})

while(1)do
  send("take1")
  class,color,getpose,normal = data()
  -- 界面控制机械臂
  if class == "JM" then
    MovL(RelPoint(GetPose(),getpose.coordinate),"SYNC=1")
  end
  if class == "JM" and color == "S" then
    MovL(GetPose(),"SYNC=1")
  end  
  if class == "" then
    class = "none"
  end 
  --待机点
  if class == "none" then
    MovJ(P1,"SYNC=1")
    MovJExt(相机1点, { SpeedE = 200,AccE = 200,SYNC = 1})
  end
  --主程序
  if class ~= "none" and class ~= "JM" then
    --设置物块高度
    local Offset={0,0,-70,0}
    if class == "bb" then --物块名称判断
      Offset={0,0,-60,0}
    end  
    getpose = RelPoint(getpose, Offset)
    -- 分配合格装配点
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    -- 抓取物块
    MovJ(P1,"SYNC=1")
    MovJExt(相机1点, { SpeedE = 200,AccE = 200,SYNC = 1})
    MovJ(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    MovL(getpose,"SYNC=1")
    DO(2,1)
    MovL(RelPoint(getpose,{0,0,100,0}),"SYNC=1")
    -- 移动到第二识别点
    if normal == "shi" then
      MovL(P2,"SYNC=1")
      Sleep(1000)
      send("take2")
      class = data()
    end
    -- 常规不合格装配（装配在一起）
    if normal == "ff" or class == "ff" then 
      posego = RelPoint(P3,{-30*ap,-20*bp,0,0})
      ap = ap + 1
      if ap == 3 then
        ap = 0
        bp = bp + 1
      end  
    end 
    --合格点滑轨
    if class == "ok" or normal == "ok" then
      MovJ(P1,"SYNC=1")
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