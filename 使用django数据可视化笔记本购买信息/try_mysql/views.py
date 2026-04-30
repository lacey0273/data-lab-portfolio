from django.db.models import Avg,Func,F,Value,Count, Min, Max
from django.shortcuts import render
from .models import LaptopPrice
from .echart_utils import line_chart,bar_chart,pie_chart,cpu_market_share_pie, cpu_type_distribution_bar, screen_size_pie, screen_resolution_bar



def index(request):
    #题目一   avg_price是自己取的一个名字
    question1_data = LaptopPrice.objects.values("company").annotate(avg_price=Avg('price'))

    x_data =list(question1_data.values_list("company",flat=True))
    # y_data =list(question1_data.values_list("avg_price",flat=True))
    y_data =list(question1_data.values_list( Func( F("avg_price"),function="ROUND",template="%(function)s(%(expressions)s,2)" ),flat=True))#嵌套在querySet对象里面的列表才需要加list（）
    # print(y_data)

    l1 = line_chart()  #构建折线图
    bar = bar_chart(x_data,y_data)  #构建柱形图
    # pie = pie_chart()  #构建饼图


    context = {
        # "line_chart":l1,
         "bar_chart":bar,
        # "pie_chart":pie
    }

    return render(request,'try_mysql/try_echarts.html',context)

def question_2(request):
    #取�����
    question2_data = LaptopPrice.objects.values("typename").annotate(counter=Value(1))
    q2_data = question2_data.values("typename").annotate(number = Count('counter'))
    x_data =list(q2_data.values_list("typename",flat=True))
    y_data =list(q2_data.values_list("name",flat=True))
    data = list(zip(x_data,y_data))
    pie =pie_chart(data)
    context ={
        "pie":pie
    }
    # print(q2_data)

    return(request,'try_mysql/type_name.html')

def cpu_analysis(request):
    # 1. 获取CPU市场份额数据
    market_share_data = LaptopPrice.objects.values('cpu_company')\
        .annotate(count=Count('cpu_company'))\
        .values_list('cpu_company', 'count')
    
    # 2. 获取CPU在不同类型笔记本上的分布
    type_distribution = LaptopPrice.objects.values('cpu_company', 'typename')\
        .annotate(count=Count('product'))\
        .order_by('typename', 'cpu_company')
    
    # 处理数据为图表所需格式
    types = list(LaptopPrice.objects.values_list('typename', flat=True).distinct().order_by('typename'))
    cpu_brands = list(LaptopPrice.objects.values_list('cpu_company', flat=True).distinct().order_by('cpu_company'))
    
    # 创建数据字典
    type_data = {}
    for brand in cpu_brands:
        type_data[brand] = [0] * len(types)
    
    # 填充数据
    for item in type_distribution:
        cpu = item['cpu_company']
        type_idx = types.index(item['typename'])
        type_data[cpu][type_idx] = item['count']
    
    # 生成图表
    market_share_chart = cpu_market_share_pie(market_share_data)
    type_distribution_chart = cpu_type_distribution_bar(types, type_data)
    
    context = {
        'market_share_chart': market_share_chart,
        'type_distribution_chart': type_distribution_chart
    }
    
    return render(request, 'try_mysql/cpu_analysis.html', context)

def screen_analysis(request):
    # 获取屏幕尺寸分布数据
    size_data = LaptopPrice.objects.values('inches')\
        .annotate(count=Count('inches'))\
        .values_list('inches', 'count')\
        .order_by('inches')
    
    # 获取屏幕分辨率分布数据
    resolution_data = LaptopPrice.objects.values('screenresolution')\
        .annotate(count=Count('screenresolution'))\
        .values_list('screenresolution', 'count')\
        .order_by('-count')[:10]
    
    # 计算总数和主流尺寸比例
    total_count = sum(count for _, count in size_data)
    main_size_count = sum(count for size_str, count in size_data if 14 <= float(size_str) <= 15.6)
    main_size_percentage = round(main_size_count / total_count * 100, 1)
    
    # 计算主流分辨率比例
    main_resolution_percentage = round(resolution_data[0][1] / total_count * 100, 1) if resolution_data else 0
    
    # 生成图表
    size_chart = screen_size_pie(size_data)
    resolution_chart = screen_resolution_bar(resolution_data)
    
    context = {
        'size_chart': size_chart,
        'resolution_chart': resolution_chart,
        'main_size_percentage': main_size_percentage,
        'main_resolution_percentage': main_resolution_percentage,
    }
    
    return render(request, 'try_mysql/screen_analysis.html', context)

def brand_analysis(request):
    # 获取品牌价格分布数据
    brand_price_data = LaptopPrice.objects.values('company')\
        .annotate(min_price=Min('price'), max_price=Max('price'))\
        .order_by('company')
    
    # 准备数据
    x_data = [item['company'] for item in brand_price_data]
    min_prices = [item['min_price'] for item in brand_price_data]
    max_prices = [item['max_price'] for item in brand_price_data]
    
    # 计算每个品牌的价格区间
    price_ranges = [(item['company'], item['min_price'], item['max_price']) for item in brand_price_data]
    
    # 找出价格区间最大的品牌
    max_range_brand = max(price_ranges, key=lambda x: x[2] - x[1])
    
    # 生成图表
    price_distribution_chart = bar_chart(x_data, min_prices, max_prices)
    
    context = {
        'price_distribution_chart': price_distribution_chart,
        'price_ranges': price_ranges,
        'max_range_brand': max_range_brand
    }
    
    return render(request, 'try_mysql/brand_analysis.html', context)

def product_type_analysis(request):
    # 获取笔记本类型的数量占比数据
    type_data = LaptopPrice.objects.values('typename')\
        .annotate(count=Count('typename'))\
        .order_by('typename')
    
    # 准备数据
    data = [(item['typename'], item['count']) for item in type_data]
    total_count = sum(item['count'] for item in type_data)
    
    # 计算每种类型的占比
    type_percentages = [(typename, count, round((count / total_count) * 100, 2)) for typename, count in data]
    
    # 找出占比最高的类型
    main_type, main_type_count, main_type_percentage = max(type_percentages, key=lambda x: x[1])
    
    # 生成饼图
    type_distribution_chart = pie_chart(data)

    
    context = {
        'type_distribution_chart': type_distribution_chart,
        'type_percentages': type_percentages,
        'main_type': main_type,
        'main_type_percentage': main_type_percentage
    }
    
    return render(request, 'try_mysql/product_type_analysis.html', context)


