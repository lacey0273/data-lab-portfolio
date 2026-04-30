from pyecharts.charts import Line,Bar,Pie
from pyecharts import options as opts
# 线型图
def line_chart():

    # 准备数据：
    X_data = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    Y_data = [10,20,30,32,21,60,43]

    line_chart = Line()  #创建一个实例化的对象
    line_chart = line_chart.add_xaxis(X_data) #添加X轴的数据
    line_chart = line_chart.add_yaxis("线型图青春版",Y_data) #添加Y轴的数据

    # 图的导出
    # 方式一：返回一个完整的HTML文件
    # result = line_chart.render("line_chart.html")
    # 优点： 可以获取到完整的，在Js代码中实现设置各种样式的HTML文件
    # 缺点： 如果当数据发生改变，没办法实时更新/自动更新

    # 方式二：使用render_embed()将图片的div以及样式设置相关代码通过返回数据对象的形式进行返回。
    result = line_chart.render_embed()
    # 优点：可以实现数据动态修改，通过context= 传输给前端。可以自己选择任意的区域进行渲染
    # 缺点：无法实现具体且更加细致地样式设置。

    return result  #可将数据返回给调用的位置

# 柱形图
def bar_chart(x_data, min_prices, max_prices):
    barChart = Bar()
    barChart.add_xaxis(x_data)
    barChart.add_yaxis("最低价", min_prices)
    barChart.add_yaxis("最高价", max_prices)
    barChart.set_global_opts(
        title_opts=opts.TitleOpts(title="品牌价格分布"),
        xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=30)),
        legend_opts=opts.LegendOpts(pos_bottom="10", pos_left="center", orient="horizontal"),
        tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="shadow")
    )
    return barChart.render_embed()

# 饼图
def pie_chart(data):
    pieChart = Pie()
    pieChart.add("", data,rosetype=True)
    pieChart.set_global_opts(
        title_opts=opts.TitleOpts(title="产品类型分布"),
        legend_opts=opts.LegendOpts(orient="vertical", pos_top="15%", pos_left="2%")
    )
    return pieChart.render_embed()

def cpu_market_share_pie(data):
    """
    CPU市场份额饼图
    """
    pie = Pie()
    pie.add(
        series_name="CPU品牌占比",
        data_pair=data,
        radius=["35%", "55%"],
        center=["50%", "50%"],
        label_opts=opts.LabelOpts(
            position="outside",
            formatter="{b}: {c} ({d}%)",
            font_size=12,
            font_weight="bold"
        )
    )
    pie.set_global_opts(
        title_opts=opts.TitleOpts(
            title="CPU市场份额分布",
            pos_left="center",
            pos_top="20",
            padding=[0, 0, 0, 0]
        ),
        legend_opts=opts.LegendOpts(
            orient="horizontal",
            pos_bottom="10",
            pos_left="center",
            item_gap=20
        )
    )
    return pie.render_embed()

def cpu_type_distribution_bar(x_data, y_data_dict):
    """
    CPU在不同类型笔记本上的分布柱状图
    """
    bar = Bar()
    bar.add_xaxis(x_data)
    
    for cpu_brand, counts in y_data_dict.items():
        bar.add_yaxis(
            cpu_brand,
            counts,
            stack="stack1",
            label_opts=opts.LabelOpts(is_show=False)
        )
    
    bar.set_global_opts(
        title_opts=opts.TitleOpts(
            title="CPU品牌分布",
            pos_left="center",
            pos_top="20"
        ),
        xaxis_opts=opts.AxisOpts(
            axislabel_opts=opts.LabelOpts(rotate=30)
        ),
        legend_opts=opts.LegendOpts(
            pos_bottom="10",
            pos_left="center",
            orient="horizontal",
            item_gap=20
        ),
        tooltip_opts=opts.TooltipOpts(
            trigger="axis",
            axis_pointer_type="shadow"
        )
    )
    
    return bar.render_embed()

def screen_size_pie(data):
    """
    屏幕尺寸分布饼图
    """
    # 处理数据：将尺寸分组
    size_groups = {
        "小于13寸": 0,
        "13-14寸": 0,
        "14-15.6寸": 0,
        "大于15.6寸": 0
    }
    
    for size_str, count in data:
        try:
            size = float(size_str)
            if size < 13:
                size_groups["小于13寸"] += count
            elif size <= 14:
                size_groups["13-14寸"] += count
            elif size <= 15.6:
                size_groups["14-15.6寸"] += count
            else:
                size_groups["大于15.6寸"] += count
        except (ValueError, TypeError):
            continue
    
    # 转换为列表
    pie_data = [(k, v) for k, v in size_groups.items() if v > 0]
    
    pie = Pie(init_opts=opts.InitOpts(width="100%", height="100%"))  # 添加初始化选项
    pie.add(
        series_name="笔记本屏幕",
        data_pair=pie_data,
        radius=["35%", "55%"],
        center=["50%", "50%"],
        label_opts=opts.LabelOpts(
            position="outside",
            formatter="{b}: {c} ({d}%)",
            font_size=12
        )
    )
    pie.set_global_opts(
        title_opts=opts.TitleOpts(
            title="笔记本屏幕尺寸分布",
            pos_left="center",
            pos_top="20"
        ),
        legend_opts=opts.LegendOpts(
            orient="horizontal",
            pos_bottom="10",
            pos_left="center"
        )
    )
    return pie.render_embed()

def screen_resolution_bar(data):
    """
    屏幕分辨率分布柱状图
    """
    x_data = [item[0] for item in data]
    y_data = [item[1] for item in data]
    
    bar = Bar(init_opts=opts.InitOpts(width="100%", height="100%"))  # 添加初始化选项
    bar.add_xaxis(x_data)
    bar.add_yaxis(
        "数量",
        y_data,
        label_opts=opts.LabelOpts(is_show=False)
    )
    
    bar.set_global_opts(
        title_opts=opts.TitleOpts(
            title="常见屏幕分辨率分布",
            pos_left="center",
            pos_top="20"
        ),
        xaxis_opts=opts.AxisOpts(
            axislabel_opts=opts.LabelOpts(rotate=30)
        ),
        legend_opts=opts.LegendOpts(
            pos_bottom="10",
            pos_left="center",
            orient="horizontal"
        ),
        tooltip_opts=opts.TooltipOpts(
            trigger="axis",
            axis_pointer_type="shadow"
        )
    )
    
    return bar.render_embed()




