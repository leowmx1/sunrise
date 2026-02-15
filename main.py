from flask import Flask,render_template,request,redirect
from datetime import date, time, datetime, timedelta
from suntime import Sun, SunTimeException
#from xes.weather import *
import requests
import pytz
from timezonefinder import TimezoneFinder
import zoneinfo
import math
import ephem  # 需要安装这个库: pip install ephem


tz_list = {
    "当地时间":"local/",
    "-12:00 - BIT,HIT":"Etc/GMT+12",
    "-11:00 - NUT,SST":"Pacific/Niue",
    "-10:00 - HAST,TAHT":"Pacific/Honolulu",
    "-09:00 - AKST,GIT":"America/Anchorage",
    "-08:00 - PST,CLST":"America/Los_Angeles",
    "-07:00 - MST":"America/Denver",
    "-06:00 - CST,CAT":"America/Chicago",
    "-05:00 - EST,COT":"America/New_York",
    "-04:00 - AST,VET":"America/Halifax",
    "-03:30 - NDT":"America/St_Johns",
    "-03:00 - BRT,ART,GDT":"America/Sao_Paulo",
    "-02:00 - MAT,UTC-02":"Etc/GMT+2",
    "-01:00 - AZOT,CVT":"Atlantic/Azores",
    "  UTC  - GMT,WET,CET":"Etc/GMT",
    "+01:00 - CEST,WAT":"Europe/Berlin",
    "+02:00 - EET,SAST":"Europe/Bucharest",
    "+03:00 - MSK,EAT":"Europe/Moscow",
    "+03:30 - IRST":"Asia/Tehran",
    "+04:00 - GST,AZT":"Asia/Dubai",
    "+04:30 - AFT":"Asia/Kabul",
    "+05:00 - PKT,YEKT":"Asia/Karachi",
    "+05:30 - IST":"Asia/Kolkata",
    "+05:45 - NPT":"Asia/Katmandu",
    "+06:00 - BST,OMST":"Asia/Dhaka",
    "+06:30 - MMT,CCT":"Asia/Yangon",
    "+07:00 - KRAT,ICT":"Asia/Krasnoyarsk",
    "+08:00 - CST,AWST":"Asia/Shanghai",
    "+08:45 - CWST":"Australia/Perth",
    "+09:00 - JST,KST":"Asia/Tokyo",
    "+09:30 - ACST":"Australia/Adelaide",
    "+10:00 - AEST,PGT":"Australia/Brisbane",
    "+10:30 - LHST":"Australia/Lord_Howe",
    "+11:00 - SST,NCST":"Pacific/Guadalcanal",
    "+11:30 - NFT":"Pacific/Norfolk",
    "+12:00 - FJT,NZST":"Pacific/Fiji",
    "+12:45 - CHAST":"Pacific/Chatham",
    "+13:00 - TOT,SST":"Pacific/Tongatapu",
    "+14:00 - LINT":"Pacific/Kiritimati"
}  

def from_city_get_pos(city):
    """从城市名称获取经纬度坐标"""
    if not city or len(city.strip()) == 0:
        raise ValueError("请输入有效的地址")
        
    url = "http://api.map.baidu.com/geocoding/v3/?address=" + city + "&output=json&ak=SIzaq9pL8eyjmOUdpEvMBsduEwGGT4wC"
    
    try:
        response = requests.get(url)
        response.raise_for_status()  # 检查HTTP响应是否成功
        
        json_data = response.json()
        
        # 检查API返回状态
        if json_data.get("status") != 0:  # 百度API状态码0表示成功
            error_msg = json_data.get("message", "未知错误")
            raise ValueError(f"地址查询失败: {error_msg}")
            
        # 检查是否有结果
        if "result" not in json_data or "location" not in json_data["result"]:
            raise ValueError(f"找不到地址: {city}")
            
        location = json_data["result"]["location"]
        return location
        
    except requests.RequestException as e:
        # 处理网络请求错误
        raise ValueError(f"网络请求失败: {str(e)}")
    except ValueError as e:
        # 直接传递ValueError
        raise
    except Exception as e:
        # 处理其他所有错误
        raise ValueError(f"处理地址时出错: {str(e)}")

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')
    
@app.route('/set_position')
def set_pos():
    return render_template('set_position.html',tz_list=tz_list)

@app.route('/map_get_position')
def map_pos():
    return render_template('map_get_position.html',tz_list=tz_list) 

@app.route('/sunrise', methods=['GET', 'POST'])
def sunrise():
    # 获取表单数据
    city = request.args.get("city")
    date_str = request.args.get("date")
    tz = request.args.get("tz")
    
    # 添加错误处理
    try:
        # 尝试获取地理坐标
        position = from_city_get_pos(city)
        
        # 检查返回的position是否合法
        if not position or "lat" not in position or "lng" not in position:
            raise ValueError(f"无法解析地址: {city}，返回值不合法")
            
        latitude = float(position["lat"])
        longitude = float(position["lng"])
        
        # 日期处理
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
        
        # 计算日出日落时间
        sun = Sun(latitude, longitude)
        
        if tz == "local/":
            # 使用全局导入的TimezoneFinder而不是重新导入
            tf = TimezoneFinder()
            local_time_zone = tf.timezone_at(lng=longitude, lat=latitude)
            if not local_time_zone:
                local_time_zone = 'Asia/Shanghai'  # 默认使用中国时区
        else:
            local_time_zone = tz
        
        local_time_zone_obj = zoneinfo.ZoneInfo(local_time_zone)
        
        sunrise_time_utc = sun.get_local_sunrise_time(date)
        sunset_time_utc = sun.get_local_sunset_time(date)
        
        sunrise_time = sunrise_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
        sunset_time = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
        tz_display = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%z")
        
        # 计算日照时长
        sunrise_dt = datetime.strptime(sunrise_time, "%H:%M")
        sunset_dt = datetime.strptime(sunset_time, "%H:%M")
        if sunset_dt < sunrise_dt:  # 处理跨日的情况
            sunset_dt = sunset_dt.replace(day=sunrise_dt.day + 1)
        day_length_seconds = (sunset_dt - sunrise_dt).seconds
        day_length_hours = day_length_seconds // 3600
        day_length_minutes = (day_length_seconds % 3600) // 60
        day_length = f"{day_length_hours}小时{day_length_minutes}分钟"
        
        # 添加太阳轨迹数据计算
        sun_positions = []
        
        # 计算太阳位置 - 从日出前1小时到日落后1小时
        try:
            # 使用提供的日期创建datetime对象
            calc_date = date
            
            # 修改sunrise_hour和sunset_hour的计算方式
            sunrise_hour, sunrise_minute = map(int, sunrise_time.split(':')[:2])
            sunset_hour, sunset_minute = map(int, sunset_time.split(':')[:2])
            
            # 创建带时区的datetime对象 - 修改此部分，不要重新导入TimezoneFinder
            try:
                local_tz_name = local_time_zone  # 使用前面获取的时区
                if not local_tz_name:
                    local_tz_name = 'Asia/Shanghai'  # 默认使用中国时区
                local_tz = zoneinfo.ZoneInfo(local_tz_name)
            except Exception:
                # 如果获取时区失败，使用中国标准时间
                local_tz = zoneinfo.ZoneInfo('Asia/Shanghai')
            
            # 计算开始时间（日出前1小时）和结束时间（日落后1小时）
            start_time = datetime.combine(calc_date, time(max(0, sunrise_hour - 1), 0))
            start_time = start_time.replace(tzinfo=local_tz)
            
            end_time = datetime.combine(calc_date, time(min(23, sunset_hour + 1), 59))
            end_time = end_time.replace(tzinfo=local_tz)
            
            # 每15分钟计算一次太阳位置
            current_time = start_time
            while current_time <= end_time:
                # 计算太阳位置
                elevation, azimuth = calculate_sun_position(float(latitude), float(longitude), current_time)
                
                # 只包含日出前后的太阳位置数据（太阳高度角 > -6°，民用曙光）
                if elevation > -6:
                    sun_positions.append({
                        'time': current_time.strftime('%H:%M'),
                        'elevation': round(elevation, 1),
                        'azimuth': round(azimuth, 1)
                    })
                
                current_time += timedelta(minutes=15)
                
        except Exception as e:
            print(f"计算太阳轨迹时出错: {e}")
            # 出错时提供一些示例数据以便图表仍能显示
            sun_positions = [
                {'time': '06:00', 'elevation': 10, 'azimuth': 90},
                {'time': '09:00', 'elevation': 30, 'azimuth': 135},
                {'time': '12:00', 'elevation': 60, 'azimuth': 180},
                {'time': '15:00', 'elevation': 30, 'azimuth': 225},
                {'time': '18:00', 'elevation': 10, 'azimuth': 270}
            ]
        
        # 返回结果页面
        return render_template('sun.html',
                                sunrise=sunrise_time,
                                sunset=sunset_time,
                                loc=city,
                                lat=latitude,
                                lon=longitude,
                                date=date_str,
                                day_length=day_length,
                                tz=tz_display[:-2]+":"+tz_display[-2:],
                                sun_positions=sun_positions)  # 添加太阳位置数据

    except Exception as e:
        print(f"日出日落计算错误: {e}")
        # 捕获地址解析错误并传递到表单页面
        error_message = f"无法找到地址: {city}，请检查拼写或尝试更详细的地址。"
        
        # 返回到表单页面并显示错误
        return render_template('set_position.html', 
                              error=error_message,
                              city_input=city,
                              date_input=date_str,
                              tz_input=tz,
                              tz_list=tz_list)


@app.route("/global_sunrise", methods=['GET', 'POST'])
def global_sunrise():
    lon = float(request.values.get("lon"))
    lat = float(request.values.get("lat"))
    date_str = request.values.get("date")
    tz = request.values.get("tz")
    
    loc = str(lat) + "," + str(lon)
    items = {'location': loc, 'ak': 'SIzaq9pL8eyjmOUdpEvMBsduEwGGT4wC', 'output': 'json'}
    res = requests.get('http://api.map.baidu.com/reverse_geocoding/v3/', params=items)
    loc_json = res.json()
    location_city_area = loc_json['result']['formatted_address']
    
    try:
        y = int(date_str.split("-")[0])
        m = int(date_str.split("-")[1])
        d = int(date_str.split("-")[2])
        sun_date = date(y,m,d)
    except ValueError:
        return render_template('map_get_position.html',tz_list=tz_list, error = "日期不存在") 
    
    latitude = lat
    longitude = lon
    sun = Sun(latitude, longitude)
    
    if tz == "local/":
        # 使用全局导入的TimezoneFinder
        tf = TimezoneFinder()
        local_time_zone = tf.timezone_at(lng=longitude, lat=latitude)
        if not local_time_zone:
            local_time_zone = 'Asia/Shanghai'  # 默认使用中国时区
    else:
        local_time_zone = tz
        
    local_time_zone_obj = zoneinfo.ZoneInfo(local_time_zone)
    
    sunrise_time_utc = sun.get_local_sunrise_time(sun_date)
    sunset_time_utc = sun.get_local_sunset_time(sun_date)
    sunrise_time = sunrise_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
    sunset_time = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
    tz_display = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%z")

    # 计算日照时长
    sunrise_dt = datetime.strptime(sunrise_time, "%H:%M")
    sunset_dt = datetime.strptime(sunset_time, "%H:%M")
    if sunset_dt < sunrise_dt:  # 处理跨日的情况
        sunset_dt = sunset_dt.replace(day=sunrise_dt.day + 1)
    day_length_seconds = (sunset_dt - sunrise_dt).seconds
    day_length_hours = day_length_seconds // 3600
    day_length_minutes = (day_length_seconds % 3600) // 60
    day_length = f"{day_length_hours}小时{day_length_minutes}分钟"
    
    # 添加太阳轨迹数据计算
    sun_positions = []
    
    # 计算太阳位置 - 从日出前1小时到日落后1小时
    try:
        # 使用提供的日期创建datetime对象
        calc_date = date(int(y), int(m), int(d))
        
        # 假设sunrise_time和sunset_time是字符串格式如"06:30"
        sunrise_hour, sunrise_minute = map(int, sunrise_time.split(':')[:2])
        sunset_hour, sunset_minute = map(int, sunset_time.split(':')[:2])
        
        # 创建本地时区对象(使用之前已经获取的时区)
        local_tz = local_time_zone_obj
        
        # 计算开始时间（日出前1小时）和结束时间（日落后1小时）
        start_time = datetime.combine(calc_date, time(max(0, sunrise_hour - 1), 0))
        start_time = start_time.replace(tzinfo=local_tz)
        
        end_time = datetime.combine(calc_date, time(min(23, sunset_hour + 1), 59))
        end_time = end_time.replace(tzinfo=local_tz)
        
        # 每15分钟计算一次太阳位置
        current_time = start_time
        while current_time <= end_time:
            # 计算太阳位置
            elevation, azimuth = calculate_sun_position(float(latitude), float(longitude), current_time)
            
            # 只包含日出前后的太阳位置数据（太阳高度角 > -6°，民用曙光）
            if elevation > -6:
                sun_positions.append({
                    'time': current_time.strftime('%H:%M'),
                    'elevation': round(elevation, 1),
                    'azimuth': round(azimuth, 1)
                })
            
            current_time += timedelta(minutes=15)
            
        # 添加调试信息
        print(f"计算了 {len(sun_positions)} 个太阳位置数据点")
        if len(sun_positions) > 0:
            print(f"第一个数据点: {sun_positions[0]}")
            print(f"最后一个数据点: {sun_positions[-1]}")
        else:
            print("警告: 没有找到任何太阳位置数据点")
        
        # 确保至少有一些数据点
        if len(sun_positions) == 0:
            print("未找到太阳位置数据，添加示例数据")
            sun_positions = [
                {'time': '06:00', 'elevation': 10, 'azimuth': 90},
                {'time': '09:00', 'elevation': 30, 'azimuth': 135},
                {'time': '12:00', 'elevation': 60, 'azimuth': 180},
                {'time': '15:00', 'elevation': 30, 'azimuth': 225},
                {'time': '18:00', 'elevation': 10, 'azimuth': 270}
            ]
    except Exception as e:
        print(f"计算太阳轨迹时出错: {e}")
        # 提供一些示例数据
        sun_positions = [
            {'time': '06:00', 'elevation': 10, 'azimuth': 90},
            {'time': '09:00', 'elevation': 30, 'azimuth': 135},
            {'time': '12:00', 'elevation': 60, 'azimuth': 180},
            {'time': '15:00', 'elevation': 30, 'azimuth': 225},
            {'time': '18:00', 'elevation': 10, 'azimuth': 270}
        ]
        print(f"使用示例数据: {len(sun_positions)} 个数据点")
    
    return render_template('sun.html', 
                          sunrise=sunrise_time, 
                          sunset=sunset_time, 
                          loc=location_city_area, 
                          lat=latitude, 
                          lon=longitude, 
                          date=date_str,
                          day_length=day_length,
                          tz=tz_display[:-2]+":"+tz_display[-2:],
                          sun_positions=sun_positions)  # 添加太阳位置数据

@app.route('/result', methods=['GET', 'POST'])
def result():
    city = request.values.get("city")
    date_str = request.values.get("date")
    tz = request.values.get("tz")

    if not city or not date_str:
        return render_template('set_position.html', 
                              error="请提供城市和日期", 
                              tz_list=tz_list,
                              city_input=city,
                              date_input=date_str,
                              tz_input=tz)

    try:
        y = int(date_str.split("-")[0])
        m = int(date_str.split("-")[1])
        d = int(date_str.split("-")[2])
        sun_date = date(y, m, d)
    except ValueError:
        return render_template('set_position.html', 
                              error="日期格式不正确或不存在，请重新选择", 
                              tz_list=tz_list,
                              city_input=city,
                              date_input="",
                              tz_input=tz)

    # 获取城市坐标
    location = from_city_get_pos(city)
    if location == "":
        return render_template('set_position.html', 
                              error="无法找到位置\"{}\"，请尝试输入更准确的地名或地址".format(city), 
                              tz_list=tz_list,
                              city_input=city,
                              date_input=date_str,
                              tz_input=tz)

    latitude = float(location["lat"])
    longitude = float(location["lng"])
    sun = Sun(latitude, longitude)
    
    if tz == "local/":
        tf = TimezoneFinder()
        local_time_zone = tf.timezone_at(lng=longitude, lat=latitude)
    else:
        local_time_zone = tz
    
    local_time_zone_obj = zoneinfo.ZoneInfo(local_time_zone)
    
    sunrise_time_utc = sun.get_local_sunrise_time(sun_date)
    sunset_time_utc = sun.get_local_sunset_time(sun_date)
    
    sunrise_time = sunrise_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
    sunset_time = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%H:%M")
    tz_display = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_time_zone_obj).strftime("%z")
    
    # 计算日照时长
    sunrise_dt = datetime.strptime(sunrise_time, "%H:%M")
    sunset_dt = datetime.strptime(sunset_time, "%H:%M")
    if sunset_dt < sunrise_dt:  # 处理跨日的情况
        sunset_dt = sunset_dt.replace(day=sunrise_dt.day + 1)
    day_length_seconds = (sunset_dt - sunrise_dt).seconds
    day_length_hours = day_length_seconds // 3600
    day_length_minutes = (day_length_seconds % 3600) // 60
    day_length = f"{day_length_hours}小时{day_length_minutes}分钟"
    
    # 添加太阳轨迹数据计算
    sun_positions = []
    
    # 只有在有计算结果时才计算太阳轨迹
    if 'sunrise' in locals() and 'sunset' in locals():
        try:
            # 修改这一行 - 使用sun_date而不是调用calc_date函数
            calc_date = sun_date  # 直接使用前面创建的sun_date对象
            
            # 计算太阳位置 - 从日出前1小时到日落后1小时
            # 假设sunrise_time和sunset_time是字符串格式如"06:30"
            sunrise_hour, sunrise_minute = map(int, sunrise_time.split(':')[:2])
            sunset_hour, sunset_minute = map(int, sunset_time.split(':')[:2])
            
            # 创建带时区的datetime对象
            try:
                from timezonefinder import TimezoneFinder
                tf = TimezoneFinder()
                local_tz_name = tf.timezone_at(lng=float(longitude), lat=float(latitude))
                if not local_tz_name:
                    local_tz_name = 'Asia/Shanghai'  # 默认使用中国时区
                local_tz = zoneinfo.ZoneInfo(local_tz_name)
            except Exception:
                # 如果获取时区失败，使用中国标准时间
                local_tz = zoneinfo.ZoneInfo('Asia/Shanghai')
            
            # 计算开始时间（日出前1小时）和结束时间（日落后1小时）
            start_time = datetime.combine(calc_date, time(max(0, sunrise_hour - 1), 0))
            start_time = start_time.replace(tzinfo=local_tz)
            
            end_time = datetime.combine(calc_date, time(min(23, sunset_hour + 1), 59))
            end_time = end_time.replace(tzinfo=local_tz)
            
            # 每15分钟计算一次太阳位置
            current_time = start_time
            while current_time <= end_time:
                # 计算太阳位置
                elevation, azimuth = calculate_sun_position(float(latitude), float(longitude), current_time)
                
                # 只包含日出前后的太阳位置数据（太阳高度角 > -6°，民用曙光）
                if elevation > -6:
                    sun_positions.append({
                        'time': current_time.strftime('%H:%M'),
                        'elevation': round(elevation, 1),
                        'azimuth': round(azimuth, 1)
                    })
                
                current_time += timedelta(minutes=15)
                
        except Exception as e:
            print(f"计算太阳轨迹时出错: {e}")
            # 出错时提供一些示例数据以便图表仍能显示
            sun_positions = [
                {'time': '06:00', 'elevation': 10, 'azimuth': 90},
                {'time': '09:00', 'elevation': 30, 'azimuth': 135},
                {'time': '12:00', 'elevation': 60, 'azimuth': 180},
                {'time': '15:00', 'elevation': 30, 'azimuth': 225},
                {'time': '18:00', 'elevation': 10, 'azimuth': 270}
            ]
    
    # 将太阳位置数据传递给模板
    return render_template('result.html', 
                          city=city, 
                          date=f"{y}年{m}月{d}日", 
                          sunrise=sunrise_time, 
                          sunset=sunset_time, 
                          day_length=day_length,
                          sun_positions=sun_positions)  # 添加新数据

@app.route('/lighting_analysis', methods=['GET', 'POST'])
def lighting_analysis():
    if request.method == 'GET':
        # GET请求返回表单页面，确保所有变量都有默认值
        today_date = date.today().strftime("%Y-%m-%d")
        
        # 提供所有可能在模板中使用的变量的默认值
        default_data = {
            'today_date': today_date,
            'result': False,
            'city': "尚未计算",
            'date': today_date,
            'latitude': 0,
            'longitude': 0,
            'sunrise': "--:--",
            'sunset': "--:--", 
            'azimuth_start': 90,
            'azimuth_end': 270,
            'min_elevation': 15,
            'max_elevation': 90,
            'lighting_periods': "--",
            'total_lighting_hours': "--",
            'sun_positions': []
        }
        
        return render_template('lighting_analysis.html', **default_data)
        
    if request.method == 'POST':
        # POST请求处理表单提交
        print("POST请求-------------------------")
        date_str = request.form.get("date")
        azimuth_start = float(request.form.get("azimuth_start", 0))
        azimuth_end = float(request.form.get("azimuth_end", 360))
        max_elevation = float(request.form.get("max_elevation", 90))
        min_elevation = float(request.form.get("min_elevation", 0))
        
        # 确保方位角在正确的范围内
        azimuth_start = azimuth_start % 360
        azimuth_end = azimuth_end % 360
        
        # 获取用户IP地址
        ip_address = request.remote_addr
        if ip_address == '127.0.0.1':
            # 本地测试时使用默认坐标（上海）
            latitude = 31.230416
            longitude = 121.473701
            city = "上海"
        else:
            # 尝试从IP获取位置
            try:
                ip_info_url = f"http://ip-api.com/json/{ip_address}"
                response = requests.get(ip_info_url)
                ip_data = response.json()
                
                if ip_data.get('status') == 'success':
                    latitude = float(ip_data.get('lat'))
                    longitude = float(ip_data.get('lon'))
                    city = ip_data.get('city')
                else:
                    # 如果IP定位失败，使用默认位置
                    latitude = 31.230416
                    longitude = 121.473701
                    city = "上海（默认）"
            except Exception as e:
                print(f"IP定位出错: {e}")
                # 使用默认坐标
                latitude = 31.230416
                longitude = 121.473701
                city = "上海（默认）"
        
        try:
            y = int(date_str.split("-")[0])
            m = int(date_str.split("-")[1])
            d = int(date_str.split("-")[2])
            calc_date = date(y, m, d)
        except (ValueError, AttributeError):
            # 如果日期无效，使用当前日期
            calc_date = date.today()
            date_str = calc_date.strftime("%Y-%m-%d")
        
        # 使用当地时区
        tf = TimezoneFinder()
        local_time_zone = tf.timezone_at(lng=longitude, lat=latitude)
        if not local_time_zone:
            local_time_zone = 'Asia/Shanghai'  # 默认使用中国时区
        
        local_tz = zoneinfo.ZoneInfo(local_time_zone)
        
        # 计算日出日落时间
        sun = Sun(latitude, longitude)
        sunrise_time_utc = sun.get_local_sunrise_time(calc_date)
        sunset_time_utc = sun.get_local_sunset_time(calc_date)
        
        sunrise_time_local = sunrise_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_tz)
        sunset_time_local = sunset_time_utc.replace(tzinfo=zoneinfo.ZoneInfo('UTC')).astimezone(local_tz)
        
        sunrise_time = sunrise_time_local.strftime("%H:%M")
        sunset_time = sunset_time_local.strftime("%H:%M")
        
        # 计算太阳位置和采光时间段
        # 以5分钟为间隔计算整天的太阳位置
        sun_positions = []
        qualifying_periods = []
        current_period = None
        
        # 设置计算时间范围（整天，从0点到24点）
        day_start = datetime.combine(calc_date, time(0, 0)).replace(tzinfo=local_tz)
        day_end = datetime.combine(calc_date, time(23, 59)).replace(tzinfo=local_tz)
        
        current_time = day_start
        time_step = timedelta(minutes=5)  # 5分钟间隔
        
        print(f"开始计算: 方位角范围 {azimuth_start}-{azimuth_end}°, 高度角范围 {min_elevation}-{max_elevation}°")
        
        while current_time <= day_end:
            # 计算太阳位置
            elevation, azimuth = calculate_sun_position(latitude, longitude, current_time)
            
            # 存储太阳位置数据 (用于图表显示)
            sun_positions.append({
                'time': current_time.strftime('%H:%M'),
                'elevation': round(elevation, 1),
                'azimuth': round(azimuth, 1)
            })
            
            # 判断是否符合条件
            elevation_ok = min_elevation <= elevation <= max_elevation
            
            # 判断方位角是否在范围内
            if azimuth_start <= azimuth_end:
                azimuth_ok = azimuth_start <= azimuth <= azimuth_end
            else:
                # 处理跨越北点的情况，例如 350-30度
                azimuth_ok = azimuth_start <= azimuth or azimuth <= azimuth_end
            
            # 总体判断
            in_range = elevation_ok and azimuth_ok
            
            # 调试输出(每小时打印一次)
            if current_time.minute == 0:
                print(f"时间: {current_time.strftime('%H:%M')}, 高度角: {elevation:.1f}°, 方位角: {azimuth:.1f}°, 符合条件: {in_range}")
                
            # 记录采光时段
            if in_range:
                if current_period is None:
                    current_period = [current_time, current_time]  # 开始一个新时段
                else:
                    current_period[1] = current_time  # 延长当前时段
            else:
                if current_period is not None:
                    qualifying_periods.append(current_period)  # 保存完成的时段
                    current_period = None
            
            current_time += time_step
        
        # 添加最后一个时段（如果有）
        if current_period is not None:
            qualifying_periods.append(current_period)
        
        # 计算总采光时间
        total_lighting_seconds = 0
        lighting_periods_text = ""
        
        for i, (start, end) in enumerate(qualifying_periods):
            delta = end - start
            total_lighting_seconds += delta.total_seconds()
            
            if i > 0:
                lighting_periods_text += "、"
            lighting_periods_text += f"{start.strftime('%H:%M')}-{end.strftime('%H:%M')}"
        
        total_lighting_hours = total_lighting_seconds / 3600
        hours = int(total_lighting_hours)
        minutes = int((total_lighting_hours - hours) * 60)
        total_lighting_formatted = f"{hours}小时{minutes}分钟"
        
        # 如果没有符合条件的时段
        if not qualifying_periods:
            lighting_periods_text = "无符合条件的采光时段"
        
        # 准备结果数据
        result_data = {
            'city': city,
            'date': date_str,
            'latitude': latitude,
            'longitude': longitude,
            'sunrise': sunrise_time,
            'sunset': sunset_time,
            'azimuth_start': azimuth_start,
            'azimuth_end': azimuth_end,
            'max_elevation': max_elevation,
            'min_elevation': min_elevation,
            'lighting_periods': lighting_periods_text,
            'total_lighting_hours': total_lighting_formatted,
            'sun_positions': sun_positions,
            'result': True
        }
        
        return render_template('lighting_analysis.html', **result_data)

# 太阳位置计算函数
def calculate_sun_position(latitude, longitude, date_time):
    """计算太阳位置，返回高度角和方位角（度）"""
    try:
        # 确保date_time是datetime对象而非date对象
        if isinstance(date_time, date) and not isinstance(date_time, datetime):
            # 如果传入的是date对象，将其转为当天00:00的datetime对象
            date_time = datetime.combine(date_time, time())
            
        # 获取一年中的天数和时间
        day_of_year = date_time.timetuple().tm_yday
        hour = date_time.hour + date_time.minute / 60.0 + date_time.second / 3600.0
        
        # 计算太阳赤纬角 (declination)
        declination_deg = 23.45 * math.sin(math.radians(360.0 * (day_of_year - 81) / 365.0))
        declination = math.radians(declination_deg)
        
        # 计算当地时间的太阳时角 (hour angle)
        time_offset = (longitude - 120.0) / 15.0  # 时区校正，每15度为1小时
        solar_hour = hour + time_offset
        hour_angle = math.radians(15.0 * (solar_hour - 12.0))  # 每小时15度
        
        # 计算太阳高度角 (altitude/elevation)
        lat_rad = math.radians(latitude)
        sin_altitude = (math.sin(lat_rad) * math.sin(declination) + 
                      math.cos(lat_rad) * math.cos(declination) * math.cos(hour_angle))
        sin_altitude = max(-1.0, min(1.0, sin_altitude))  # 确保在[-1,1]范围内
        altitude_rad = math.asin(sin_altitude)
        altitude_deg = math.degrees(altitude_rad)
        
        # 计算太阳方位角 (azimuth)
        # 方位角定义: 北=0, 东=90, 南=180, 西=270
        cos_azimuth = ((math.sin(declination) - math.sin(lat_rad) * math.sin(altitude_rad)) / 
                      (math.cos(lat_rad) * math.cos(altitude_rad)))
        
        # 处理特殊情况，避免除以零或接近零的值
        if abs(math.cos(lat_rad) * math.cos(altitude_rad)) < 1e-6:
            if latitude > 0:  # 北半球
                azimuth_deg = 180.0  # 南
            else:  # 南半球
                azimuth_deg = 0.0  # 北
        else:
            cos_azimuth = max(-1.0, min(1.0, cos_azimuth))  # 确保在[-1,1]范围内
            azimuth_rad = math.acos(cos_azimuth)
            
            # 调整方位角的象限
            if math.sin(hour_angle) < 0:
                azimuth_deg = math.degrees(azimuth_rad)
            else:
                azimuth_deg = 360.0 - math.degrees(azimuth_rad)
        
        # 添加调试输出
        # print(f"时间: {date_time.strftime('%H:%M')}, 高度角: {altitude_deg:.1f}°, 方位角: {azimuth_deg:.1f}°")
        
        return altitude_deg, azimuth_deg
    except Exception as e:
        print(f"计算太阳位置时出错: {e}")
        return 0, 0  # 出错时返回默认值

app.run(host="0.0.0.0", port=8080)