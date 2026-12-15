--1.创建并连接TCP
function link()  
  err, socket = TCPCreate(false, "192.168.1.11",3316)
  print("link err"..err)  
  if err == 0 then    
    TCPStart(socket, 0)  
  end
end
--2.发送触发字符
function send (text)  
  TCPWrite(socket, text, 0)
end

function data()  
  --3.接收TCP数据
	err, RecBuf = TCPRead(socket, 0, "string")  
	print("read err"..err)  
	msg = RecBuf.buf  
	print ("\r".."接收内容"..msg.."\r")  
	--4.字符分割
	local coordinate = {}  
	string.gsub(msg,'[^'..","..']+',function(w) table.insert(coordinate,w)end)  
	--5.分配
	class = coordinate[1]  
	color = coordinate[2]  
	x = coordinate[3]  
	y = coordinate[4]  
	z = coordinate[5]  
	r = coordinate[6]  
	normal = coordinate[7]  
	distance = coordinate[8]  
	local p={coordinate={x,y,z,r},user=0, tool = 0}  
  --6.返回数据
	return err,class,color,p,normal
end






Option={SpeedL=50, AccL=20, Start=10, ZLimit=50, End=50,SYNC =1}
--1.定义数组
local classname = {" "," "}
local classpose = {P3,P4}
--2.连接TCP
link ()
while(ture) do  
  --3.触发视觉
  send ("take")  
  --4.接收数据
  err,class,color,p,normal = data() 
  --5.运动
  if class ~= "none" then
    --5.1 偏移
    local Offset = {0,0,0,0}    
    p = RelPoint(p,Offset)  
    --5.2 装配点
    for i,v in ipairs (classname) do      
      if v == class then        
        posego = classpose[i]      
      end    
    end    
    --5.3 运动到不合格点
    if normal == "不合格" then 
      posego = P2  
    end    
    --5.4 装配
    Jump(pose,Option)    
    DO(1,0)   
    DO(2,1)   
    Jump(posego,Option)  
    DO(2,0)    
    DO(1,1)  
    Sleep(500)    
    DO(1,0) 
  else
    --5.5 待机
    MovJ(P1)
    Sleep(1000)
  end
end
