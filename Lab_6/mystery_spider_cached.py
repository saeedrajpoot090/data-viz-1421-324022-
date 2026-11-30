import scrapy
import re
from scrapy.exceptions import DropItem

# Map rating words to numeric ratings
RATING_MAP = {
    'One': 1,
    'Two': 2,
    'Three': 3,
    'Four': 4,
    'Five': 5
}

class CleanPipeline:
    def process_item(self, item, spider):
        # 1. Turn price into a float
        if item.get('price'):
            cleaned_price = ''.join(c for c in item['price'] if c.isdigit() or c == '.')
            item['price'] = float(cleaned_price) if cleaned_price else 0.0
        
        # 2. Extract numeric stock from availability text using regex: (\d+) available
        if item.get('availability'):
            match = re.search(r'\((\d+)\s+available\)', item['availability'])
            item['availability'] = int(match.group(1)) if match else 0
        
        # 3. Convert rating word to integer (1-5)
        if item.get('rating'):
            item['rating'] = RATING_MAP.get(item['rating'], 0)
            
        return item

class BudgetPipeline:
    def process_item(self, item, spider):
        # Drop items costing more than £50
        if item.get('price', 0.0) > 50.0:
            raise DropItem(f"Book price is over £50: {item['price']}")
        return item

class MysterySpider(scrapy.Spider):
    name = 'mystery_cached'
    start_urls = ['https://books.toscrape.com/catalogue/category/books/mystery_3/index.html']
    
    custom_settings = {
        'ITEM_PIPELINES': {
            'mystery_spider_cached.CleanPipeline': 300,
            'mystery_spider_cached.BudgetPipeline': 400,
        },
        'HTTPCACHE_ENABLED': True,
        'HTTPCACHE_DIR': 'httpcache',
        'LOG_LEVEL': 'WARNING'  # Keep console logs clean
    }

    def parse(self, response):
        for book in response.css('article.product_pod'):
            rating_class = book.css('p.star-rating::attr(class)').get()
            rating = rating_class.replace('star-rating', '').strip() if rating_class else None
            
            book_url = book.css('h3 a::attr(href)').get()
            if book_url:
                yield response.follow(
                    book_url, 
                    callback=self.parse_book, 
                    cb_kwargs={'rating': rating}
                )

        next_page = response.css('li.next a::attr(href)').get()
        if next_page is not None:
            yield response.follow(next_page, callback=self.parse)

    def parse_book(self, response, rating):
        title = response.css('div.product_main h1::text').get()
        price = response.css('p.price_color::text').get()
        upc = response.xpath('//th[text()="UPC"]/following-sibling::td/text()').get()
        availability = response.xpath('//th[text()="Availability"]/following-sibling::td/text()').get()
        
        yield {
            'title': title,
            'price': price,
            'upc': upc,
            'availability': availability,
            'rating': rating
        }
