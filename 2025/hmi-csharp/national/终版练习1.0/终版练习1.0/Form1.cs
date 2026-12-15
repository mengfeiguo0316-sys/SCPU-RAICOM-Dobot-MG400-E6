using MvCameraControl;
using Newtonsoft.Json;
using STTech.BytesIO.Tcp;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace 终版练习1._0
{
    public partial class Form1 : Form
    {
        public TcpClient b;
        bool isOped = false;
        readonly DeviceTLayerType ksbsb = DeviceTLayerType.MvGigEDevice | DeviceTLayerType.MvUsbDevice;
        List<IDeviceInfo> sbxz = new List<IDeviceInfo>();
        IDevice qrsb = null;
        bool txcj = false;
        bool xjlx = false;
        Thread txjslx = null;
        public IFrameOut txbc;
        public readonly object txbcs = new object();
        public int jishu = 1;
        float zongshu;
        float buhegeshu;
        public string pythonlj = @"C:\Users\96485\miniconda3\envs\yolov8\python.exe";
        public string jiaobenlj = @"E:\keshihuajiemiancunfangqu\Yolov8yuanma\ultralytics-main\chaodashujuji\triangle_datasetshujuji2\yolov8_infer4.py";
        public string moxinglj = @"E:\keshihuajiemiancunfangqu\Yolov8yuanma\ultralytics-main\chaodashujuji\triangle_datasetshujuji3\runs\detect\train\weights\best.pt";
        public Form1()
        {
            InitializeComponent();
            b = new TcpClient();
            CheckForIllegalCrossThreadCalls = false;
            p.SelectedObject = b;
            b.OnConnectedSuccessfully += B_OnConnectedSuccessfully;
            b.OnDataReceived += B_OnDataReceived;
            b.Host = "127.0.0.1";
            b.Port = 3316;
            SDKSystem.Initialize();
            RefreshDeviceList();
            Control.CheckForIllegalCrossThreadCalls = false;
            pictureBox3.SizeMode = PictureBoxSizeMode.Zoom;
        }

        private void RefreshDeviceList()
        {
            DeviceEnumerator.EnumDevices(ksbsb,out sbxz);
        }

        private void B_OnDataReceived(object sender, STTech.BytesIO.Core.DataReceivedEventArgs e)
        {
            print($"接收数据{e.Data.EncodeToString("UTF-8")}");
            print1($"{e.Data.EncodeToString("UTF-8")}");
        }

        private void print1(string v)
        {
            string[] A = v.Split(',');
            int changdu = A.Length;
            if(changdu==1)
            {
                if (A[0] == "合格" | A[0]=="不合格")
                {
                    textBox10.Text = A[0];
                }
                if (A[0]=="合格")
                {
                    textBox10.BackColor = Color.Green;
                }
                if (A[0]=="不合格")
                {
                    buhegeshu++;
                    textBox10.BackColor = Color.Red;
                }
            }
            else if(changdu==7)
            {
                TextBox[] textBoxes = {textBox3, textBox4, textBox5, textBox6, textBox7, textBox8, textBox9};
                int i = 0;
                zongshu++;
                foreach(string a in A)
                {
                    if(i<textBoxes.Length)
                    {
                        textBoxes[i].Text = a;
                        i++;
                    }
                    else
                    {
                        break;
                    }
                }
            }
            else if(changdu ==2)
            {
                TextBox[] textBoxes = {textBox11,textBox12};
                int i = 0;
                foreach (string a in A)
                {
                    if(i<textBoxes.Length)
                    {
                        textBoxes[i].Text = a;
                        i++;
                    }
                    else
                    {
                        break;
                    }
                }
            }
            float ok = ((zongshu - buhegeshu) / zongshu) * 100;
            textBox14.Text = ok.ToString()+"%";

            if(jianchashifoutianma())
            {
                baocundaobiaoge();
                qingchu();
            }
        }

        private void baocundaobiaoge()
        {
            object[] textBoxes = { textBox3.Text, textBox4.Text, textBox5.Text, textBox6.Text, textBox7.Text, textBox8.Text, textBox9.Text, textBox10.Text, textBox11.Text, textBox12.Text };
            DataGridView xuanzebiaoge = textBox10.Text =="合格"?biaoge1 : biaoge2;
            xuanzebiaoge.Rows.Add(textBoxes);
        }

        private bool jianchashifoutianma()
        {
            TextBox[] textBoxes = {textBox3, textBox4, textBox5, textBox6, textBox7, textBox8, textBox9 ,textBox10, textBox11, textBox12 };
            foreach(var jiancha in textBoxes)
            {
                if(string.IsNullOrWhiteSpace(jiancha.Text))
                {
                    return false;
                }
            }
            return true;
        }

        private void print(string v)
        {
            ABB.AppendText($"[{DataSetDateTime.Local}]{v}\r\n");
        }

        private void B_OnConnectedSuccessfully(object sender, STTech.BytesIO.Core.ConnectedSuccessfullyEventArgs e)
        {
            print("连接成功");
        }

        private void button2_Click(object sender, EventArgs e)
        {
            string A = $"take1";
            send(A);
        }

        private void send(string a)
        {
            byte[]A = Encoding.UTF8.GetBytes(a);
            b.Send(A);
        }

        private void button3_Click(object sender, EventArgs e)
        {
            string A = $"take2";
            send(A);
        }

        private void button4_Click(object sender, EventArgs e)
        {
            ABB.Text = string.Empty;
            qingchu();
        }

        private void qingchu()
        {
            TextBox[] textBoxes = { textBox3, textBox4, textBox5, textBox6, textBox7, textBox8, textBox9, textBox10, textBox11, textBox12 };
            foreach(TextBox textbox in textBoxes)
            {
                textbox.Text = string.Empty;
            }
        }

        private void button5_Click(object sender, EventArgs e)
        {
            string x = textBox5.Text;
            string y = textBox6.Text;
            string z = textBox7.Text;
            string r = textBox8.Text;
            string A = $"JM,S,{x},{y},{z},{r}";
            send(A);
        }

        private void label14_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,{shu},0,0,0";
            send(A);
        }

        private void label15_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,-{shu},0,0,0";
            send(A);
        }

        private void label17_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,{shu},0,0";
            send(A);
        }

        private void label16_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,-{shu},0,0";
            send(A);
        }

        private void label19_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,0,{shu},0";
            send(A);
        }

        private void label18_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,0,-{shu},0";
            send(A);
        }

        private void label21_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,0,0,{shu}";
            send(A);
        }

        private void label20_Click(object sender, EventArgs e)
        {
            string shu = textBox13.Text;
            string A = $"JM,S,0,0,0,-{shu}";
            send(A);
        }

        private void button6_Click(object sender, EventArgs e)
        {
            string A = $"none";
            send(A);
        }

        private void button1_Click(object sender, EventArgs e)
        {
            if(isOped==false)
            {
                isOped = true;
                b.Connect();
                button1.Text = "断开连接";
                button1.BackColor = Color.Red;
            }
            else
            {
                isOped=false;
                b.Disconnect();
                button1.Text = "连接视觉";
                button1.BackColor = Color.Green;
            }
        }

        private void button7_Click(object sender, EventArgs e)
        {
            RefreshDeviceList();
            IDeviceInfo xzdxjxx = sbxz[0];
            if(txcj==false)
            {
                qrsb = DeviceFactory.CreateDevice(xzdxjxx);
                qrsb.Open();
                qrsb.Parameters.SetEnumValueByString("","");
                qrsb.Parameters.SetEnumValueByString("TriggerMode","Off");
                txjslx = new Thread(ReciveThreadProcess);
                txjslx.Start();
                txcj = true;
                int ljxj = qrsb.StreamGrabber.StartGrabbing();
                button7.Text = "断开连接";
                button7.BackColor = Color.Red;
            }
            else
            {
                txcj = false;
                int dklj = qrsb.StreamGrabber.StopGrabbing();
                if(txjslx!=null&&txjslx.IsAlive)
                {
                    txjslx.Join();
                }
                if(qrsb!=null)
                {
                    qrsb.Close();
                    qrsb.Dispose();
                    qrsb = null;
                }
                button7.Text = "连接相机";
                button7.BackColor = Color.Green;
            }
        }

        private void ReciveThreadProcess()
        {
            int SDK;
            while(txcj)
            {
                IFrameOut cctx;
                SDK = qrsb.StreamGrabber.GetImageBuffer(1000,out cctx);
                if(MvError.MV_OK==SDK)
                {
                    if(xjlx)
                    {
                        qrsb.VideoRecorder.InputOneFrame(cctx.Image);
                    }
                    lock(txbcs)
                    {
                        txbc = cctx.Clone() as IFrameOut;
                    }
                    if(!pictureBox1.IsDisposed&&pictureBox1.Handle!=IntPtr.Zero)
                    {
                        qrsb.ImageRender.DisplayOneFrame(pictureBox1.Handle,cctx.Image);
                    }
                    qrsb.StreamGrabber.FreeImageBuffer(cctx);
                }
            }
        }

        private void button8_Click(object sender, EventArgs e)
        {
            ImageFormatInfo txpz;
            txpz.FormatType = ImageFormatType.Jpeg;
            txpz.JpegQuality = 80;
            SaveImage(txpz);
            MessageBox.Show("已保存到E盘");
        }

        private int SaveImage(ImageFormatInfo txpz)
        {
            string lj = "E:\\可视化界面存放区\\实时检测临时图片";
            string wjm = Path.Combine(lj,$"{jishu}."+ txpz.FormatType.ToString());
            lock(txbcs)
            {
                jishu++;
                return qrsb.ImageSaver.SaveImageToFile(wjm,txbc.Image,txpz,CFAMethod.Equilibrated);
            }
        }

        private void button11_Click(object sender, EventArgs e)
        {
            using (var tpxz = new OpenFileDialog
            {
                Filter = "(*.jpg;*.jpeg)|*.jpg;*.jpeg",
            })
            {
                if(tpxz.ShowDialog()==DialogResult.OK)
                {
                    pictureBox3.Image = new Bitmap(tpxz.FileName);
                    pictureBox3.ImageLocation = tpxz.FileName;
                }
            }
        }

        private void button12_Click(object sender, EventArgs e)
        {
            var pzlj = new ProcessStartInfo
            {
                FileName = pythonlj,
                Arguments = $@"""{jiaobenlj}"" ""{pictureBox3.ImageLocation}"" ""{moxinglj}""",
                UseShellExecute = false,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                CreateNoWindow = true,
                StandardOutputEncoding = System.Text.Encoding.UTF8,
                StandardErrorEncoding = System.Text.Encoding.UTF8,
            };
            using (var jingcheng = new Process { StartInfo = pzlj})
            {
                try
                {
                    jingcheng.Start();
                }
                catch { }
                string shuchuxinxi = jingcheng.StandardOutput.ReadToEnd();
                string cuowuxinxi = jingcheng.StandardError.ReadToEnd();
                jingcheng.WaitForExit();
                if(jingcheng.ExitCode !=0)
                {
                    return;
                }
                int jsonkaishi = shuchuxinxi.IndexOf('[');
                int jsonjieshu = shuchuxinxi.LastIndexOf(']')+1;
                if(jsonkaishi==-1||jsonjieshu<=jsonkaishi)
                {
                    return;
                }
                string jsonshuju = shuchuxinxi.Substring(jsonkaishi,jsonjieshu-jsonkaishi);
                var jiancejieguo = JsonConvert.DeserializeObject<yolov8jiancejieguo[]>(jsonshuju);
                if(jiancejieguo==null||jiancejieguo.Length==0)
                {
                    return;
                }
                Bitmap daikuangtupian = new Bitmap(pictureBox3.Image);
                using (Graphics huitu =Graphics.FromImage(daikuangtupian))
                {
                    Pen huabi = new Pen(Color.Red,5);
                    Font ziti = new Font("Arial",30,FontStyle.Bold);
                    Brush huashu = new SolidBrush(Color.Red);
                    foreach(var jieguo in jiancejieguo)
                    {
                        float x = (float)jieguo.x1;
                        float y = (float)jieguo.y1;
                        float kuandu = (float)(jieguo.x2 - jieguo.x1);
                        float gaodu = (float)(jieguo.y2 - jieguo.y1);

                        x = Math.Max(0,x);
                        y = Math.Max(0,y);
                        kuandu = Math.Min(daikuangtupian.Width - x, kuandu);
                        gaodu = Math.Min(daikuangtupian.Height - y, gaodu);

                        huitu.DrawRectangle(huabi,x,y,kuandu,gaodu);
                        huitu.DrawString(jieguo.class_name,ziti,huashu,x,y-15>0?y-15:0);
                    }
                }
                pictureBox3.Image = daikuangtupian;
                MessageBox.Show($"成功检测到{jiancejieguo.Length}个目标");
            }
        }
    }

    internal class yolov8jiancejieguo
    {
        public string class_name { get; set; }
        public double x1 { get; set; }

        public double y1 { get; set; }

        public double x2 { get; set; }

        public double y2 { get; set; }
    }
}
