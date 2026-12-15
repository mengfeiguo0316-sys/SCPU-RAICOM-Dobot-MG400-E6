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
  local getpose = {coordinate{x,y,z,r},user = 0,tool = 0}
  return err,class,color,getpose,normal
end  