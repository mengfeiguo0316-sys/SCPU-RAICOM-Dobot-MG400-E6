local Option={SpeedL=50, AccL=20, Start=10, ZLimit=50, End=50,SYNC=1}
local classname = {"",""}
local classpose = {P1,P2}
link()

while(1)do
  send("take")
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
    --运动到第二个识别点
    if 什么条件 then
      Jump(P3,Option)
      --触发拍照
      send("")
      err,class,color,getpose,normal = data()
    end  
    --分配存点
    for i,v in ipairs(classname)do
      if v == class then
        posego = classpose[i]
      end
    end
    if normal == "不合格" then
      posego = P2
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