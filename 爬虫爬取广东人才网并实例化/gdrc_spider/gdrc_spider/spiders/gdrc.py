import scrapy
import random
from scrapy import signals
import csv
import os


class GdrcSpider(scrapy.Spider):
    name = 'gdrc'  # 爬虫名称（必须与运行命令一致）
    allowed_domains = ['www.gdrc.com']
    start_page = 1  # 起始页码
    end_page = 5  # 先爬1-5页测试，后续改125
    request_interval = 5  # 5秒间隔

    # 存储所有数据
    all_jobs = []

    def start_requests(self):
        """生成所有页码的请求"""
        for page_num in range(self.start_page, self.end_page + 1):
            # 构造完整URL（Scrapy不支持params参数）
            url = f'https://www.gdrc.com/index.php?m=&c=jobs&a=jobs_list&page={page_num}'
            yield scrapy.Request(
                url=url,
                headers={
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6",
                    "Connection": "keep-alive",
                    "Referer": f"https://www.gdrc.com/index.php?m=&c=jobs&a=jobs_list&page={page_num - 1 if page_num > 1 else 1}",
                    "Upgrade-Insecure-Requests": "1",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0",
                },
                cookies={
                    "PHPSESSID": "medogjd2pgc595tlqlqoi2euj7",
                    "think_language": "zh-CN",
                    "think_template": "defaultTemp",
                    "Hm_lvt_dea004b7c7be0290ca8e638269833d11": "1765506460",
                    "HMACCOUNT": "74D693D6A74BFFDA",
                    "Hm_lpvt_dea004b7c7be0290ca8e638269833d11": "1765506575"
                },
                meta={'page_num': page_num},
                callback=self.parse,
                dont_filter=True  # 避免重复请求过滤
            )

    def parse(self, response):
        """解析单页数据"""
        page_num = response.meta['page_num']
        self.logger.info(f"===== 开始解析第 {page_num} 页 =====")

        # 提取所有职位项
        job_items = response.xpath('//div[@class="positionItemBorder"]/a[@target="_blank"]')
        if not job_items:
            self.logger.warning(f"第 {page_num} 页未找到职位数据")
            return

        for item in job_items:
            job_info = {}
            # 职位链接
            job_link = item.xpath('./@href').extract_first('')
            job_info['链接'] = f"https://www.gdrc.com{job_link}" if job_link and not job_link.startswith(
                'http') else job_link
            # 职位ID
            if 'id=' in job_info['链接']:
                job_info['职位ID'] = job_info['链接'].split('id=')[-1].split('&')[0]
            # 职位名称
            job_info['职位名称'] = item.xpath('.//span[@class="title"]/text()').extract_first('').strip()
            # 薪资
            job_info['薪资'] = item.xpath('.//span[@class="wages"]/text()').extract_first('').strip()
            # 经验/学历
            welfare = item.xpath('.//div[@class="welfareBorder"]/div[@class="welfare"]/text()').extract()
            job_info['经验要求'] = welfare[0].strip() if len(welfare) > 0 else ''
            job_info['学历要求'] = welfare[1].strip() if len(welfare) > 1 else ''
            # 公司信息
            job_info['公司名称'] = item.xpath('.//div[@class="companyName"]/text()').extract_first('').strip()
            job_info['公司行业及规模'] = item.xpath('.//div[@class="industry"]/text()').extract_first('').strip()
            # HR信息
            job_info['HR姓名'] = item.xpath('.//div[@class="hrName"]/text()').extract_first('').strip()
            job_info['HR职位'] = item.xpath('.//div[@class="hrGrade"]/text()').extract_first('').strip()

            self.all_jobs.append(job_info)

        self.logger.info(f"第 {page_num} 页解析完成，共 {len(job_items)} 条数据")

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        spider = super().from_crawler(crawler, *args, **kwargs)
        crawler.signals.connect(spider.on_close, signals.spider_closed)
        return spider

    def on_close(self, reason):
        """爬虫结束保存数据"""
        self.logger.info(f"\n===== 爬取结束 =====")
        self.logger.info(f"总数据量：{len(self.all_jobs)} 条")

        if self.all_jobs:
            # 保存CSV到项目根目录
            csv_path = os.path.join(os.getcwd(), '广东人才网招聘信息.csv')
            with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.DictWriter(f, fieldnames=self.all_jobs[0].keys())
                writer.writeheader()
                writer.writerows(self.all_jobs)
            self.logger.info(f"数据已保存至：{csv_path}")

            # 预览前3条
            self.logger.info("\n前3条数据预览：")
            for i, job in enumerate(self.all_jobs[:3], 1):
                self.logger.info(f"\n【第{i}条】")
                for k, v in job.items():
                    self.logger.info(f"{k}: {v}")
        else:
            self.logger.warning("未爬取到任何数据！")