# -*- coding: utf-8 -*-
"""
豆瓣电影 TOP250 爬虫 —— 优化版
功能：抓取豆瓣电影 TOP250 的 标题 / 评分 / 链接 / 一句话简介，存成 CSV
作者：你
日期：2026-07-31
"""

import requests
from bs4 import BeautifulSoup
import csv
import time

# ============ 配置区（要改参数只动这里）============
BASE_URL = 'https://movie.douban.com/top250'          # 豆瓣 TOP250 基础地址
OUTPUT_FILE = 'douban_top250.csv'                      # 输出文件名
TOTAL_PAGES = 10                                       # 一共几页（250 部 / 每页 25）
PER_PAGE = 25                                          # 每页多少部
SLEEP_TIME = 1                                         # 每页之间停几秒（礼貌爬虫，别太快）

# 请求头：伪装成 Chrome 浏览器，不加会被豆瓣拒绝（403）
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                  'AppleWebKit/537.36 (KHTML, like Gecko) '
                  'Chrome/120.0.0.0 Safari/537.36'
}


def fetch_one_page(start):
    """抓取单页数据，返回这一页所有电影的列表。
    参数 start：分页偏移量（0、25、50……）
    返回：[{标题, 评分, 链接, 简介}, ...]；失败返回空列表。
    """
    url = f'{BASE_URL}?start={start}'
    resp = requests.get(url, headers=HEADERS, timeout=10)
    resp.raise_for_status()  # 状态码不是 200 就抛异常（比如 403、404）

    soup = BeautifulSoup(resp.text, 'html.parser')
    items = soup.find_all('div', class_='item')  # 每部电影包在 class="item" 的 div 里

    movies = []
    for item in items:
        # 标题：一个电影有 2 个 span.title，第 1 个是中文名，取 [0]
        title = item.find('span', class_='title').text
        # 评分：<span class="rating_num">9.7</span>
        rating = item.find('span', class_='rating_num').text
        # 链接：<div class="hd"><a href="...">，取 a 标签的 href 属性
        link = item.find('div', class_='hd').a['href']

        # 一句话简介（豆瓣改版后结构：<p class="quote"><span>台词</span></p>）
        # 少数电影没有简介，要先判断在不在，没有就留空
        quote_p = item.find('p', class_='quote')
        quote = quote_p.span.text.strip() if quote_p and quote_p.span else ''

        movies.append([title, rating, link, quote])

    return movies


def main():
    print('=' * 50)
    print('豆瓣电影 TOP250 爬虫')
    print(f'目标：抓取 {TOTAL_PAGES * PER_PAGE} 部电影 → {OUTPUT_FILE}')
    print('=' * 50)

    total = 0  # 累计抓到多少部

    # 打开 CSV 文件准备写入
    # utf-8-sig 带 BOM，Excel 双击打开中文不乱码
    with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow(['电影标题', '评分', '链接', '一句话简介'])

        for page in range(TOTAL_PAGES):
            start = page * PER_PAGE
            print(f'[第 {page + 1}/{TOTAL_PAGES} 页] 正在抓取... ', end='', flush=True)

            try:
                movies = fetch_one_page(start)
            except requests.exceptions.Timeout:
                print('失败！请求超时，跳过本页')
                continue
            except requests.exceptions.RequestException as e:
                print(f'失败！网络错误：{e}，跳过本页')
                continue
            except Exception as e:
                print(f'失败！未知错误：{e}，跳过本页')
                continue

            # 逐条写入，单条解析失败不影响其他
            for m in movies:
                writer.writerow(m)
            total += len(movies)
            print(f'抓到 {len(movies)} 部，累计 {total} 部')

            # 每页之间停一下，别给豆瓣服务器太大压力
            if page < TOTAL_PAGES - 1:
                time.sleep(SLEEP_TIME)

    print('=' * 50)
    print(f'全部完成！共抓取 {total} 部电影')
    print(f'结果已保存到：{OUTPUT_FILE}')
    print('=' * 50)


# 程序入口：直接运行这个文件时执行 main()；被 import 时不执行
if __name__ == '__main__':
    main()
