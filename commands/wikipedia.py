import requests
import wikipediaapi
wiki = wikipediaapi.Wikipedia('Risa-Assistant (support@inet-tech.net)', 'en')

def get_thumbnail_url(page_title, size=400):
    url = "https://en.wikipedia.org/w/api.php"
    params = {
        "action": "query",
        "format": "json",
        "formatversion": 2,
        "prop": "pageimages",
        "piprop": "thumbnail",
        "pithumbsize": size, 
        "titles": page_title,
    }
    headers = {"User-Agent": "Risa-Assistant (support@inet-tech.net) python-requests"}

    response = requests.get(url, params=params, headers=headers).json()
    pages = response.get("query", {}).get("pages", [])

    if pages and "thumbnail" in pages[0]:
        print(pages[0]["thumbnail"]["source"])
        return pages[0]["thumbnail"]["source"]
    return None
def wikipediaSummary(query):
    page = wiki.page(query)
    if page.exists():
        imageURL = get_thumbnail_url(page.title)
        return page.summary.split('\n')[0] , imageURL
    else:
        return "No Wikipedia article found for the given query."
if __name__ == "__main__":
    query = "Python (programming language)"
    summary = wikipediaSummary(query)
    print(summary)