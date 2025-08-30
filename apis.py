import requests
import pandas as pd
from time import sleep

url_idea = "https://online.idea.rs/v2/offers?per_page=48&page="
url_maxi = "https://www.maxi.rs/api/v1/?operationName=ProductList&variables=%7B%22productListingType%22%3A%22PROMOTION_SEARCH%22%2C%22lang%22%3A%22sr%22%2C%22productCodes%22%3A%22%22%2C%22categoryCode%22%3A%22%22%2C%22excludedProductCodes%22%3A%22%22%2C%22brands%22%3A%22%22%2C%22keywords%22%3A%22%22%2C%22productTypes%22%3A%22%22%2C%22lazyLoadCount%22%3A10%2C%22pageNumber%22%3A{page}%2C%22sort%22%3A%22%22%2C%22searchQuery%22%3A%22%22%2C%22hideUnavailableProducts%22%3Atrue%2C%22maxItemsToDisplay%22%3A0%7D&extensions=%7B%22persistedQuery%22%3A%7B%22version%22%3A1%2C%22sha256Hash%22%3A%221a23aaf3bd4d480792a5cde364828f36bd10990787c2f4bc2b4fd1715e21aa69%22%7D%7D"
url_maxi_product = "https://www.maxi.rs/api/v1/?operationName=ProductDetails&variables=%7B%22productCode%22%3A%22{product_code}%22%2C%22lang%22%3A%22sr%22%7D&extensions=%7B%22persistedQuery%22%3A%7B%22version%22%3A1%2C%22sha256Hash%22%3A%2294234a147b498c3ac1ee5dd9a02e68de22415160b981639ff1cf4113e845dfda%22%7D%7D"
url_dis = "https://www.dis.rs/api/Dis/Articles?actionId=41284&page={page}&perPage=20"
url_dis_dates = "https://www.dis.rs/api/User/Sale/24"

def get_products_idea(url):
    try:
        print(f"IDEA Get page count...")
        response = requests.get(url_idea + '1').json()
    except Exception as e:
        with open("error_log.txt", "a") as f:
            f.write(f"Error fetching data from {url_idea}: {e}\n\n\n")
        return None
    
    sleep(1)

    page_count = response['_page']['page_count']
    total = response['_page']['item_count']
    data = []
    
    for page in range(0, page_count + 1):
        req_url = url + str(page)
        try:
            print(f"IDEA Fetching page {page}...")
            products = requests.get(req_url).json()['products']
    
            for p in products:
                data.append({
                    'name': p.get('name'),
                    'discount_price': p.get('offer', {}).get('price', {}).get('formatted_price'), 
                    'original_price': p.get('offer', {}).get('original_price', {}).get('formatted_price'), 
                    'start_on': p.get('offer', {}).get('start_on'), 
                    'end_on': p.get('offer', {}).get('end_on'), 
                    'market': 'Idea'
                })
        except Exception as e:
            with open("error_log.txt", "a") as f:
                f.write(f"Error fetching data from {req_url}: {e}\n\n\n")
            return None
        sleep(1.5)

    df = pd.DataFrame(data).drop_duplicates()
    
    # formatting the price
    price_cols = ['original_price', 'discount_price']
    for col in price_cols:
        df[col] = (
            df[col]
                .astype(str)
                .str.replace(r'[^0-9,]', '', regex=True)
                .str.replace(',', '.')
                .replace('nan', None)
                .astype('float')
            )
        
    df["start_on"] = pd.to_datetime(df["start_on"], format="%d.%m.%Y.")
    df["end_on"] = pd.to_datetime(df["end_on"], format="%d.%m.%Y.")
    
    print('IDEA TOTAL:', total)
    return df

def get_products_maxi(url):
    headers = {
        'Content-Type': 'application-json'
    }
    
    ######################### GET DETAILS #########################
    try:
        page_url = url.format(page=0)
        response = requests.get(page_url, headers=headers).json().get('data', {}).get('productList', {})
    except Exception as e:
        with open("error_log.txt", "a") as f:
            f.write(f"Error fetching data from {page_url}: {e}\n\n\n")
    
    pagination = response.get('pagination', {})
    page_count = pagination.get('totalPages')
    total = pagination.get('totalResults')
    data = []
    
    ######################### GET PRODUCTS #########################
    for page in range(0, page_count):
        page_url = url.format(page=page)
        print(f"Maxi Fetching page {page}...")
        try:
            products = requests.get(page_url, headers=headers).json().get('data', {}).get('productList', {}).get('products', {})
        except Exception as e:
            with open("error_log.txt", "a") as f:
                f.write(f"Error fetching data from {page_url}: {e}\n\n\n")
        sleep(2)
    
        ######################### PRODUCT DETAILS #########################
        for product in products:
            try:
                product_code = product.get('code')
                product_detail = requests.get(url_maxi_product.format(product_code=product_code), headers=headers).json().get('data', {}).get('productDetails', {}).get('potentialPromotions')[0]
            except Exception as e:
                with open("error_log.txt", "a") as f:
                    f.write(f"Error fetching data from {page_url}: {e}\n\n\n")

            start_on = product_detail.get('fromDate')
            end_on = product_detail.get('toDate')
            data.append({
                'name': product.get('name'), 
                'discount_price': product.get('price').get('discountedPriceFormatted'), 
                'original_price': product.get('price').get('unitPrice'), 
                'start_on': start_on, 
                'end_on': end_on, 
                'market': 'Maxi'
            })
            sleep(1.5)

    ######################### RESULT #########################
    df = pd.DataFrame(data)
    df['start_on'] = pd.to_datetime(df['start_on'], format='%d/%m/%y', errors='coerce')
    df['end_on'] = pd.to_datetime(df['end_on'], format='%d/%m/%y', errors='coerce')
    
    df['discount_price'] = (
        df['discount_price']
            .astype(str)
            .str.replace(r'[^0-9,]', '', regex=True)
            .str.replace(',', '.')
            .replace('nan', None)
            .astype('float')
        )
    df.drop_duplicates(inplace=True)
    
    print('MAXI TOTAL:', total)
    return df

def get_products_dis(url):
    try:
        page_url = url.format(page=0)
        total = requests.get(page_url).json().get('totalCount')
    except Exception as e:
        with open("error_log.txt", "a") as f:
            f.write(f"Error fetching data from {page_url}: {e}\n\n\n")
    
    page_count = total // 20 + 1
    data = []

    ##################### START AND END DATE #####################
    try:
        dates = requests.get(url_dis_dates).json()
    except Exception as e:
        with open("error_log.txt", "a") as f:
            f.write(f"Error fetching data from {page_url}: {e}\n\n\n")

    start_on = dates.get('starts')
    end_on = dates.get('ends')
    print(start_on, end_on)

    for page in range(1, page_count + 1):
        print(f"DIS Fetching page {page}...")
        page_url = url.format(page=page)
        try:
            products = requests.get(page_url).json().get('data')
        except Exception as e:
            with open("error_log.txt", "a") as f:
                f.write(f"Error fetching data from {page_url}: {e}\n\n\n")
    
        for product in products:
            data.append({
                'name': product.get('name'), 
                'discount_price': product.get('discountedPrice'),
                'original_price': product.get('price'), 
                'market': 'DIS'
            })

        sleep(1)
    
    print('DIS Total:', total)

    df = pd.DataFrame(data)
    df.drop_duplicates(inplace=True)
    df['start_on'] = start_on
    df['end_on'] = end_on
    df['start_on'] = pd.to_datetime(df['start_on'], errors='coerce')
    df['end_on'] = pd.to_datetime(df['end_on'], errors='coerce')
    
    return df

if __name__ == '__main__':
    # df_idea = get_products_idea(url_idea)
    # print(df_idea)
    # df_maxi = get_products_maxi(url_maxi)
    # print(df_maxi)
    df_dis = get_products_dis(url_dis)
    print(df_dis)

