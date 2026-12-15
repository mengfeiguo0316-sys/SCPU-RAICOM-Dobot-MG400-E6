using MvCameraControl;
using STTech.BytesIO.Tcp;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace _2025._8._1国赛练习1
{
    public partial class Form1 : Form
    {
        public TcpClient b;
        bool isOpend = false;
        readonly DeviceTLayerType ksbsb = DeviceTLayerType.MvGigEDevice | DeviceTLayerType.MvUsbDevice;
        List<IDeviceInfo> sbxz = new List<IDeviceInfo>();
        IDevice qrsb = null;
        bool txcj = false;
        bool xjlx = false;
        Thread txjslx = null;
        public IFrameOut txbc;
        public readonly object txbcs = new object();
        List<IDeviceInfo> sbxz2 = new List<IDeviceInfo>();
        IDevice qrsb2 = null;
        bool txcj2 = false;
        bool xjlx2 = false;
        Thread txjslx2 = null;
        public IFrameOut txbc2;
        public readonly object txbcs2 = new object();
        public Form1()
        {
            InitializeComponent();
            b= new TcpClient();
            CheckForIllegalCrossThreadCalls = false;
            p.SelectedObject = b;
            b.OnConnectedSuccessfully += B_OnConnectedSuccessfully;
            b.OnDataReceived += B_OnDataReceived;
            b.Host = "127.0.0.1";
            b.Port = 4001;
            SDKSystem.Initialize();
            RefreshDeviceList();
            Control.CheckForIllegalCrossThreadCalls = false;
        }

        private void RefreshDeviceList()
        {
            DeviceEnumerator.EnumDevices(ksbsb,out sbxz);
            DeviceEnumerator.EnumDevices(ksbsb, out sbxz2);
        }

        private void B_OnDataReceived(object sender, STTech.BytesIO.Core.DataReceivedEventArgs e)
        {
            print($"接收数据{e.Data.EncodeToString("UTF-8")}");
            print1($"{e.Data.EncodeToString("UTF-8")}");
        }

        private void print1(string v)
        {
            string[]A = v.Split(',');
            TextBox[] textBoxes = {textBox3, textBox4, textBox5, textBox6, textBox7, textBox8, textBox9, textBox10, textBox11, textBox12, textBox13};
            int i = 0;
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
            int lie = 0;
            int wbnr = 0;
            int hang = biaoge.Rows.Add();
            // 关键修复：循环次数取textBoxes长度和A数组长度的较小值
            int maxLoop = Math.Min(textBoxes.Length, A.Length);
            while (lie<maxLoop)
            {
               lie++;
               wbnr++;
               biaoge.Rows[hang].Cells[lie-1].Value = A[wbnr-1];
            }
            /*自动保存图片*/
            if (A[0] == "zheng")//增加了 "A.Length > 0" 的判断，防止数组越界
            {
                ImageFormatInfo txpz; // 关键修复：创建对象实例
                txpz.FormatType = ImageFormatType.Jpeg;
                txpz.JpegQuality = 80;
                SaveImage(txpz);
                MessageBox.Show("已保存到E盘");
            }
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
            string A = $"take";
            send(A);
        }

        private void send(string a)
        {
            byte[] A = Encoding.UTF8.GetBytes(a);
            b.Send(A);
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

        private void button3_Click(object sender, EventArgs e)
        {
            ABB.Text = string.Empty;
            TextBox[] textBoxes = { textBox3, textBox4, textBox5, textBox6, textBox7, textBox8, textBox9, textBox10, textBox11, textBox12, textBox13 };
            foreach(TextBox textbox in textBoxes)
            {
                textbox.Text = string.Empty;
            }
        }

        private void label15_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,{shu},0,0,0";
            send(A);
        }

        private void label16_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,-{shu},0,0,0";
            send(A);
        }

        private void label18_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,{shu},0,0";
            send(A);
        }

        private void label17_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,-{shu},0,0";
            send(A);
        }

        private void label22_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,0,{shu},0";
            send(A);
        }

        private void label21_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,0,-{shu},0";
            send(A);
        }

        private void label20_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,0,0,{shu}";
            send(A);
        }

        private void label19_Click(object sender, EventArgs e)
        {
            string shu = textBox14.Text;
            string A = $"JM,S,0,0,0,-{shu}";
            send(A);
        }

        private void button4_Click(object sender, EventArgs e)
        {
            string A = $"D,0,0,0,0,0";
            send(A);
        }

        private void button1_Click(object sender, EventArgs e)
        {
            if(isOpend==false)
            {
                isOpend = true;
                b.Connect();
                button1.Text = "断开连接";
                button1.BackColor = Color.Red;
            }
            else
            {
                isOpend = false;
                b.Disconnect();
                button1.Text = "连接视觉";
                button1.BackColor = Color.Green;
            }
        }

        private void button6_Click(object sender, EventArgs e)
        {
            RefreshDeviceList();
            IDeviceInfo xzxjdxx = sbxz[0];//确认相机的选中
            if(txcj==false)
            {
                qrsb = DeviceFactory.CreateDevice(xzxjdxx);
                qrsb.Open();//打开相机
                qrsb.Parameters.SetEnumValueByString("","");
                qrsb.Parameters.SetEnumValueByString("TriggerMode", "Off");
                txcj = true;
                txjslx = new Thread(ReceiveThreadProcess);
                txjslx.Start();
                int xjlj = qrsb.StreamGrabber.StartGrabbing();
                button6.Text = "断开连接";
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
                button6.Text = "连接视觉";
            }
        }

        private void ReceiveThreadProcess()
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
                    if(!pictureBox1.IsDisposed&& pictureBox1.Handle!=IntPtr.Zero)
                    {
                        qrsb.ImageRender.DisplayOneFrame(pictureBox1.Handle,cctx.Image);
                    }
                    qrsb.StreamGrabber.FreeImageBuffer(cctx);
                }
            }
        }

        private void button7_Click(object sender, EventArgs e)
        {
            ImageFormatInfo txpz;
            txpz.FormatType = ImageFormatType.Jpeg;
            txpz.JpegQuality = 80;
            SaveImage(txpz);
            MessageBox.Show("已保存到E盘");
        }

        private int SaveImage(ImageFormatInfo txpz)
        {
            string lj = "E:\\可视化界面存放区\\保存图片";
            string wjm = Path.Combine(lj,"梦之星空"+"_fn"+txbc.FrameNum.ToString()+"."+ txpz.FormatType.ToString());
            lock(txbcs)
            {
                return qrsb.ImageSaver.SaveImageToFile(wjm,txbc.Image,txpz,CFAMethod.Equilibrated);
            }
        }

        private void button9_Click(object sender, EventArgs e)
        {
            RefreshDeviceList();
            IDeviceInfo xzxjdxx2 = sbxz2[1];
            if (txcj2 == false)
            {
                qrsb2 = DeviceFactory.CreateDevice(xzxjdxx2);
                qrsb2.Open();
                qrsb2.Parameters.SetEnumValueByString("", "");
                qrsb2.Parameters.SetEnumValueByString("TriggerMode", "Off");
                txcj2 = true;
                txjslx2 = new Thread(ReceiveThreadProcess2);
                txjslx2.Start();
                int xjlj2 = qrsb2.StreamGrabber.StartGrabbing();
                button9.Text = "断开连接";
            }
            else
            {
                txcj2 = false;
                int dklj2 = qrsb2.StreamGrabber.StopGrabbing();
                if (txjslx2 != null && txjslx2.IsAlive)
                {
                    txjslx2.Join();
                }
                if (qrsb2 != null)
                {
                    qrsb2.Close();
                    qrsb2.Dispose();
                    qrsb2 = null;
                }
                button9.Text = "连接视觉";
            }
        }

        private void ReceiveThreadProcess2()
        {
            int SDK2;
            while (txcj2)
            {
                IFrameOut cctx2;
                SDK2 = qrsb2.StreamGrabber.GetImageBuffer(1000, out cctx2);
                if (MvError.MV_OK == SDK2)
                {
                    if (xjlx2)
                    {
                        qrsb2.VideoRecorder.InputOneFrame(cctx2.Image);
                    }
                    lock (txbcs2)
                    {
                        txbc2 = cctx2.Clone() as IFrameOut;
                    }
                    if (!pictureBox2.IsDisposed && pictureBox2.Handle != IntPtr.Zero)
                    {
                        qrsb2.ImageRender.DisplayOneFrame(pictureBox2.Handle, cctx2.Image);
                    }
                    qrsb2.StreamGrabber.FreeImageBuffer(cctx2);
                }
            }
        }

        private void button8_Click(object sender, EventArgs e)
        {
            ImageFormatInfo txpz2;
            txpz2.FormatType = ImageFormatType.Jpeg;
            txpz2.JpegQuality = 80;
            SaveImage2(txpz2);
            MessageBox.Show("已保存到E盘");
        }

        private int SaveImage2(ImageFormatInfo txpz2)
        {
            string lj2 = "E:\\可视化界面存放区\\保存图片";
            string wjm2 = Path.Combine(lj2, "梦之星空" + "_fn" + txbc2.FrameNum.ToString() + "." + txpz2.FormatType.ToString());
            lock (txbcs2)
            {
                return qrsb2.ImageSaver.SaveImageToFile(wjm2, txbc2.Image, txpz2, CFAMethod.Equilibrated);
            }
        }
    }
}
