function connect()                          --TCP连接程序
  err, socket = TCPCreate(false,"192.168.1.11" , 2001)
  print("Err:"..err)
  if err == 0 then
	  TCPStart(socket, 0)
  end
end

function send(text)                     --TCP发送数据
  TCPWrite(socket, text,0)
end

function TCP_ReciveData()                       --TCP接收数据并解析
  err, RecBuf = TCPRead(socket, 0, "string")
  msg = RecBuf.buf
  print("\r".."接收内容："..msg.."\r")
  --字符分割
  local coordination = {}
  string.gsub(msg,'[^'..","..']+',function(w) table.insert(coordination,w)end)
  class = coordination[1]
  color=coordination[2]
  if class ~= "none" then
    Pos_x =tonumber(coordination[3])
    Pos_y = tonumber(coordination[4])
    Pos_z = tonumber(coordination[5])
    Pos_r = tonumber(coordination[6])
    normal = coordination[7]
  end
  pose= {coordinate = {Pos_x,Pos_y,Pos_z,Pos_r},user = 0,tool = 0}
  do return err,class,normal,pose end
end


local Option={SpeedL=50, AccL=20, Start=10, ZLimit=80, End=50,SYNC=1}
local classname = {"wifi"}
local classPos = {P8}
connect() --连接TCP
while(true) do
  TCP_SendData("take")
  err,class,normal,pose = TCP_ReciveData() 
  if class ~= "none" then
    for i,v in ipairs(classname) do
      if v == class  then
        pose2 = classPos[i]
      end
    end
    if normal == "不合格" then
      posego = P9
    end
    Jump(pose, Option)
    DO(1,0)
    DO(2,1)
    Jump(posego, Option)
    DO(1,1)
    DO(2,0)
    Sleep(500)
    DO(1,0)
  else
    MovJ(P7)
    Sleep(1000)
  end
end
