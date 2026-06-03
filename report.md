# گزارش مستندات پروژه سیستم پرسش و پاسخ گراف دانش

این مستند شامل جزئیات فنی و عملیاتی سیستم پرسش و پاسخ (QA) مبتنی بر گراف دانش و مدل‌های زبانی (LLM) است.

## ۱. مشخصات گراف
- **نام Dataset در Fuseki:** `ds` (آدرس محلی: `http://localhost:3030/ds/sparql`)
- **موضوع گراف:** این گراف دانش حاوی اطلاعات مربوط به ثبت اختراعات (Patents) در حوزه تکنولوژی‌های نوین است. مفاهیم اصلی شامل شماره اختراع، عنوان، تاریخ ثبت، مخترعان، سازمان‌های مالک و دسته‌بندی‌های تکنولوژی (مانند هوش مصنوعی، یادگیری عمیق، حسگرها و ارتباطات خودرویی) می‌باشد.

---

## ۲. الگوهای SPARQL
در این سامانه از سیستم Template-based استفاده شده است. ۵ الگوی تعریف شده عبارتند از:

### الف) لیست کردن اختراعات (`list_patents`)
این الگو برای دریافت لیست کلی اختراعات به همراه عناوین آن‌ها استفاده می‌شود.
```sparql
PREFIX onto: <http://example.org/ontology/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?patent ?title ?filedOn
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title .
    OPTIONAL { ?patent onto:filedOn ?filedOn . }
}
ORDER BY ?title
LIMIT 20
```

### ب) فیلتر بر اساس سال (`patents_after_year`)
این الگو اختراعاتی که بعد از یک سال مشخص ثبت شده‌اند را استخراج می‌کند.
```sparql
PREFIX onto: <http://example.org/ontology/>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>

SELECT ?patent ?title ?filedOn
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:filedOn ?filedOn .
    FILTER (?filedOn > "__YEAR__-12-31"^^xsd:date)
}
ORDER BY ?filedOn
LIMIT 20
```

### ج) جستجو بر اساس تکنولوژی (`patents_by_technology`)
یافتن اختراعات مرتبط با یک حوزه تکنولوژی مشخص.
```sparql
PREFIX onto: <http://example.org/ontology/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?patent ?title ?technology ?technologyLabel
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:hasTechnology ?technology .
    OPTIONAL { ?technology rdfs:label ?technologyLabel . }
    FILTER (
        CONTAINS(LCASE(STR(?technology)), LCASE("__TECHNOLOGY__")) ||
        CONTAINS(LCASE(STR(?technologyLabel)), LCASE("__TECHNOLOGY__"))
    )
}
ORDER BY ?title
LIMIT 20
```

### د) یافتن مخترع بر اساس عنوان (`find_inventors_by_patent_title`)
یافتن تیم مخترعین یک پتنت خاص با استفاده از بخشی از عنوان آن.
```sparql
PREFIX onto: <http://example.org/ontology/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT ?patent ?title ?inventor ?inventorName
WHERE {
    ?patent a onto:Patent ;
            onto:hasTitle ?title ;
            onto:hasInventor ?inventor .
    OPTIONAL { ?inventor rdfs:label ?inventorName . }
    FILTER (CONTAINS(LCASE(STR(?title)), LCASE("__TITLE__")))
}
ORDER BY ?inventorName
LIMIT 20
```

### ه) شمارش بر اساس تکنولوژی (`count_patents_by_technology`)
این الگو تعداد اختراعات مرتبط با یک تکنولوژی خاص را شمارش می‌کند.
```sparql
PREFIX onto: <http://example.org/ontology/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

SELECT (COUNT(DISTINCT ?patent) AS ?count)
WHERE {
    ?patent a onto:Patent ;
            onto:hasTechnology ?technology .
    OPTIONAL { ?technology rdfs:label ?technologyLabel . }
    FILTER (
        CONTAINS(LCASE(STR(?technology)), LCASE("__TECHNOLOGY__")) ||
        CONTAINS(LCASE(STR(?technologyLabel)), LCASE("__TECHNOLOGY__"))
    )
}
```

---

## ۳. سوال‌های طبیعی
سامانه به سوالات متنوعی پاسخ می‌دهد، از جمله:
1. "Show all patents."
2. "Which patents were filed after 2017?"
3. "Which patents are about sensor?"
4. "Who invented Power control device for vehicle?"
5. "How many patents are about machine learning?"

---

## ۴. خروجی خام Fuseki
نتایج اجرای کوئری‌ها در قالب JSON از سمت Fuseki دریافت می‌شود و در فایل‌های خروجی نوشته می‌شود.

**نمونه خروجی برای سوال سوم (count):**
```json
{
  "head": { "vars": ["count"] },
  "results": {
    "bindings": [
      {
        "count": {
          "type": "literal",
          "datatype": "http://www.w3.org/2001/XMLSchema#integer",
          "value": "31"
        }
      }
    ]
  }
}
```

---

## ۵. پاسخ نهایی تولیدشده
مدل زبانی با تحلیل خروجی خام، پاسخ نهایی را به زبان طبیعی تولید می‌کند:

1. **سوال:** "Show all patents."
   - **پاسخ:** (لیستی از عناوین اختراعات مانند Method for folding in a motor vehicle exterior mirror و غیره)
2. **سوال:** "Which patents were filed after 2017?"
   - **پاسخ:** "The patents filed after 2017 include 'Deployable tape establishing visibility in field environments', 'Driver information module or replica thereof', and others."
3. **سوال:** "How many patents are about sensor?"
   - **پاسخ:** "There are 31 patents about sensor."

---

## ۶. توضیح Pipeline
فرآیند کاری این سامانه بر پایه معماری "Template-based Question Answering" طراحی شده است که در آن مدل زبانی نقش واسط هوشمند بین زبان طبیعی و ساختار داده‌ای گراف را ایفا می‌کند.

### مراحل گام‌به‌گام کار (Workflow)
**۱. دریافت و تحلیل پرسش:** کاربر سوال خود را به زبان انگلیسی (مثلاً "Find patents about AI") وارد می‌کند.

**۲. انتخاب الگو و استخراج پارامتر (Template Selection):** این مرحله بحرانی‌ترین بخش است. مدل زبانی (LLM) لیستی از تمامی الگوهای موجود (TEMPLATES) و خلاصه‌ای از آنتولوژی (شامل کلاس‌ها و ویژگی‌های کلیدی) را دریافت می‌کند. سپس تصمیم می‌گیرد که کدام الگو برای پاسخ به سوال مناسب است و پارامترهای متغیر (مانند نام تکنولوژی) را از متن سوال جدا می‌کند. خروجی این مرحله یک فایل JSON ساختاریافته است.

**۳. تولید کوئری نهایی:** کد برنامه پارامترهای دریافتی را در قسمت‌های مشخص شده در الگوی SPARQL جایگذاری می‌کند. برای امنیت بیشتر و جلوگیری از خطا، کاراکترهای خاص در پارامترها Escape می‌شوند.

**۴. ارتباط با پایگاه داده (Fuseki Integration):** کوئری نهایی با استفاده از کتابخانه `SPARQLWrapper` به نقطه اتصال (Endpoint) آپاچی فیوزکی ارسال می‌شود. فیوزکی گراف را جستجو کرده و نتایج را در قالب استاندارد JSON SPARQL Results بازمی‌گرداند.

**۵. تفسیر نتایج و پاسخ‌دهی (Answer Generation):** نتایج خام دیتابیس معمولاً برای کاربر نهایی قابل فهم نیستند (حاوی URIهای پیچیده یا جداول خشک). مدل زبانی در این مرحله مجموعه‌ای از سوال کاربر، کوئری اجرا شده و نتایج خام را دریافت کرده و یک جمله کامل و روان به زبان انسانی تولید می‌کند.

### نقش مدل زبانی (LLM)
- **درک معنایی (Semantic Parsing):** تشخیص هدف کاربر بدون نیاز به وارد کردن کلمات کلیدی دقیق.
- **تولید پاسخ سنتز شده (Answer Synthesis):** ترکیب چندین رکورد داده در قالب یک پاسخ کوتاه و مفید.
- **مدیریت خطا:** در صورتی که پاسخی در گراف یافت نشود، LLM می‌تواند به جای نمایش یک جدول خالی، پیامی محترمانه به کاربر بدهد.

### محدودیت‌های سامانه
- **انعطاف‌پذیری محدود:** سیستم تنها به الگوهای از پیش تعریف شده پاسخ می‌دهد. اگر کاربر سوالی بپرسد که الگویی برای آن وجود ندارد، سیستم با خطا مواجه شده یا پاسخ نادرست می‌دهد.
- **وابستگی به کیفیت Prompt:** عملکرد بخش انتخاب الگو کاملاً وابسته به کیفیت "Ontology Summary" ارائه شده به مدل است. در گراف‌های بسیار بزرگ، مدیریت این خلاصه دشوار می‌شود.
- **عدم پشتیبانی از استنتاج پیچیده (Reasoning):** سیستم برای سوالاتی که نیاز به محاسبات ریاضی پیچیده یا استنتاج‌های چند مرحله‌ای (Multi-hop) خارج از الگوها دارند، مناسب نیست.
- **تأخیر (Latency):** به دلیل فراخوانی دو مرحله‌ای API مدل زبانی (یک بار برای انتخاب الگو و یک بار برای تولید پاسخ)، سرعت پاسخگویی به سرعت شبکه و مدل وابسته است.

