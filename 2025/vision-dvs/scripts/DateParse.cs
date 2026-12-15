using System;
using System.Text;
using System.Windows.Forms;
using Script.Methods;

public partial class UserScript:ScriptMethods,IProcessMethods
{
    //the count of process
	//执行次数计数
    int processCount; 
	string character_data; //日期信息
	int year;	//年
	int month;	//月
	int day;	//日
	int dataall;
	
    /// <summary>
    /// Initialize the field's value when compiling
	/// 预编译时变量初始化
    /// </summary>
    public void Init()
    {
        //You can add other global fields here
		//变量初始化，其余变量可在该函数中添加
        processCount = 0;
        character_data = null;
        year = 0;
		month = 0;
		day = 0;	
    }

    /// <summary>
    /// Enter the process function when running code once
	/// 流程执行一次进入Process函数
    /// </summary>
    /// <returns></returns>
    public bool Process()
    {
        //You can add your codes here, for realizing your desired function
		//每次执行将进入该函数，此处添加所需的逻辑流程处理
        //MessageBox.Show("Process Success");
        
        GetStringValue("character",ref character_data);//获取外部日期字符串信息存储内部自定义变量character_data
        
        
        //字符分割存放于数组中
        string[] arry = character_data.Split('/');//string 数据类型  []-表示数组 arry-数组名称  Split（）字符分割函数

        year = int.Parse(arry[0]);		//int.Pares()字符串转int类型函数
        month = int.Parse(arry[1]);
        day = int.Parse(arry[2]);
		dataall = year*10000+month*100+day;
       
        
        //赋值输出
        SetIntValue("data_out",dataall);

        
        	       
        return true;
    }
}
                            