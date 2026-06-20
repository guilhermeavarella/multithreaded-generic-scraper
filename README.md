# Multithreaded Generic Scraper
This is a data web scraper that uses custom configuration via a YAML settings file and saves the scraped data to a CSV file.  
The program allows data extraction from multiple sources at once, by default, using multiple threads for fast data retrieving.

## Usage
> This program requires PyYAML and BeautifulSoup4. You can easily install by running:
> ```
> pip install pyyaml
> pip install beautifulsoup4
> ```

Run the program by providing the YAML settings file:
```
$ python3 scraper.py settings.yaml
```
Check **EXAMPLE.yaml** for settings reference setup.