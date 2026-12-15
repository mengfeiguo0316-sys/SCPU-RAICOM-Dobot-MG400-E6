using STTech.BytesIO.Core;
using STTech.BytesIO.Tcp;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace 睿抗机器人大赛
{
    public partial class Form1 : Form
    {
        public TcpClient b;
        bool isOpent = false;
        public Form1()
        {
            InitializeComponent();
            b = new TcpClient();
            CheckForIllegalCrossThreadCalls =false;
            p.SelectedObject = b;
            b.OnConnectedSuccessfully += B_OnConnectedSuccessfully;
            b.OnDataReceived += B_OnDataReceived;
            b.Host = "127.0.0.1";
            b.Port = 4003;
        }

        private void B_OnConnectedSuccessfully(object sender, ConnectedSuccessfullyEventArgs e)
        {
            throw new NotImplementedException();
        }

        private void B_OnDataReceived(object sender, STTech.BytesIO.Core.DataReceivedEventArgs e)
        {
            print($"{e.Data.EncodeToString("UTf-8")}");
        }

        private void print(string v)
        {
            ABB.AppendText($"{v}\r\n");
        }



        private void da_Click(object sender, EventArgs e)
        {
            if (isOpent == false)
            {
                b.Connect();
                isOpent = true;
                da.Text = "断开连接";
                da.BackColor = Color.Green;
                
                
            }
            else
            {
                b.Disconnect();
                isOpent = false;
                da.Text = "连接视觉";
                da.BackColor = Color.Red;
            }
        }

        private void ABB_TextChanged(object sender, EventArgs e)
        {

        }
    }
}
