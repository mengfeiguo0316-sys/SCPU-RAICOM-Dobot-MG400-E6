namespace 睿抗机器人大赛
{
    partial class Form1
    {
        /// <summary>
        /// 必需的设计器变量。
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// 清理所有正在使用的资源。
        /// </summary>
        /// <param name="disposing">如果应释放托管资源，为 true；否则为 false。</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows 窗体设计器生成的代码

        /// <summary>
        /// 设计器支持所需的方法 - 不要修改
        /// 使用代码编辑器修改此方法的内容。
        /// </summary>
        private void InitializeComponent()
        {
            this.groupBox1 = new System.Windows.Forms.GroupBox();
            this.ABB = new System.Windows.Forms.RichTextBox();
            this.da = new System.Windows.Forms.Button();
            this.p = new System.Windows.Forms.PropertyGrid();
            this.groupBox1.SuspendLayout();
            this.SuspendLayout();
            // 
            // groupBox1
            // 
            this.groupBox1.Controls.Add(this.ABB);
            this.groupBox1.Controls.Add(this.da);
            this.groupBox1.Controls.Add(this.p);
            this.groupBox1.Location = new System.Drawing.Point(111, 40);
            this.groupBox1.Name = "groupBox1";
            this.groupBox1.Size = new System.Drawing.Size(1150, 747);
            this.groupBox1.TabIndex = 0;
            this.groupBox1.TabStop = false;
            this.groupBox1.Text = "dobot";
            // 
            // ABB
            // 
            this.ABB.Location = new System.Drawing.Point(103, 124);
            this.ABB.Name = "ABB";
            this.ABB.Size = new System.Drawing.Size(987, 590);
            this.ABB.TabIndex = 1;
            this.ABB.Text = "";
            this.ABB.TextChanged += new System.EventHandler(this.ABB_TextChanged);
            // 
            // da
            // 
            this.da.BackColor = System.Drawing.Color.Red;
            this.da.Location = new System.Drawing.Point(439, 37);
            this.da.Name = "da";
            this.da.Size = new System.Drawing.Size(220, 50);
            this.da.TabIndex = 0;
            this.da.Text = "断开连接";
            this.da.UseVisualStyleBackColor = false;
            this.da.Click += new System.EventHandler(this.da_Click);
            // 
            // p
            // 
            this.p.Location = new System.Drawing.Point(250, 243);
            this.p.Name = "p";
            this.p.Size = new System.Drawing.Size(130, 130);
            this.p.TabIndex = 2;
            this.p.Visible = false;
            // 
            // Form1
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(9F, 18F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(1410, 835);
            this.Controls.Add(this.groupBox1);
            this.Name = "Form1";
            this.Text = "Form1";
            this.groupBox1.ResumeLayout(false);
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.GroupBox groupBox1;
        private System.Windows.Forms.PropertyGrid p;
        private System.Windows.Forms.RichTextBox ABB;
        private System.Windows.Forms.Button da;
    }
}

