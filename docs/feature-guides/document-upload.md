# Document Upload & Preprocessing

Before you can annotate or analyze your data, you need to bring it into your DATS workspace. DATS handles a wide variety of data modalities, including text, images, audio, and video files, as well as live web pages.

Every document brought into DATS runs through an automated machine-learning pipeline that extracts text and computes the additional data required by the project's enabled features.

## 1\. Accessing the Upload Dialog

Because uploading data adds it directly to your corpus, the upload process is initiated from the **Search View**.

1. Navigate to the **Search View** (magnifying glass icon in the left navigation bar).
2. Look at the top toolbar (just above the search results).
3. Click the **Upload Documents** icon (usually depicted as a cloud with an up arrow). This opens the Document Upload Dialog.

![Document Upload Dialog](../assets/upload-ui.png)

_The Document Upload Dialog allows you to bring files and websites into your DATS project._

## 2\. Uploading Files vs. URLs

The upload dialog is divided into two main sections, allowing you to ingest data from your local computer or directly from the web.

### Upload Files (Left Panel)

Use this side for files you already have saved locally.

- **Supported Formats:** PDF, DOCX, TXT, HTML, various image formats (PNG, JPG), audio (MP3, WAV), and video (MP4). You can also upload ZIP archives containing multiple files.
- **How to use:** Simply drag and drop your files into the blue dashed box, or click the box to open your computer's file browser. Once selected, click the **Upload Files** button to begin processing.

### Upload URLs (Right Panel)

DATS features an integrated web crawler. If you want to analyze online news articles, blogs, or other web pages, you don't need to save them as PDFs first.

- **How to use:** Paste the URLs of the websites you want to upload into the text box (one URL per line).
- **URL requirements:** Each URL must use HTTP or HTTPS, and its host must resolve only to public IP addresses. DATS rejects malformed URLs, unresolvable hosts, and local or private network addresses before a crawler job starts or is retried. The same rules apply to redirects and embedded images while crawling: DATS skips disallowed pages and removes disallowed images from their pages.
- Click **Upload URLs** (or **Start Crawler Job!**). DATS will visit the websites, scrape the main text content (ignoring navigation menus and ads), download embedded media, and upload them as clean documents.

## 3\. Preprocessing Settings (The Cog Icon)

Between the two upload panels, you will see a small **Settings (Cog) icon**. Clicking this reveals vital settings that dictate how DATS processes your newly uploaded data.

_It is highly recommended to review these settings before initiating a large upload!_

- **Language:** By default, this is set to Auto, meaning DATS will attempt to detect the language of the text. If your entire corpus is in a specific language (e.g., German), explicitly selecting de can improve processing accuracy.
- **Pages per chunk:** _(Crucial for large texts)_ Large files (like a 300-page book) cannot be processed by AI models all at once. DATS splits them into smaller "Documents" (grouped in a File-Folder). The default is 10 pages per chunk. You can adjust this based on your preferred reading and analysis size.
  - **Pre-split HTML:** If an HTML file already marks its pages with comments like `<!-- page 12 -->` (as Mistral OCR writes them) directly in its body, DATS splits it at these markers instead, and the chunk names show the marked page numbers. Set Pages per chunk to 1 to keep each marked part (a page, or a chapter if you marked chapters) as its own document.
- **Extract images:** Toggle whether DATS should extract images embedded within PDFs and HTML pages and process them as separate image documents.

## 4\. The Processing Pipeline and Upload Jobs

Once you click upload, your documents appear in the **Upload Jobs** section at the bottom of the dialog. For a URL upload, **Abort the job** stops the started crawler job, and **Retry the job** requeues a failed or stopped crawler job.

You will see a progress bar for each file. Depending on the size and modality of the file, this process can take some time. Behind the scenes, DATS is running your data through a complex, multi-modal pipeline:

- **Audio/Video:** Automatically transcribed into text using Speech-to-Text models.
- **Images:** Captioned automatically; object detection runs if its feature is enabled.
- **Text:** Cleaned and split into chunks; named entities (people, organizations, locations) are recognised if entity annotations are enabled.
- **Embeddings:** Semantic vectors are calculated for text and images if a feature that needs them (Semantic Search, RAG Chat, Annotation Scaling, Concepts Over Time Analysis, Tag Recommendations) is enabled.

_(For a deep dive into the technical architecture of this pipeline, refer to the [Technical Appendix: The Preprocessing Pipeline](../technical-details/preprocessing-pipeline.md))._

## 5\. Monitoring Success: The Document Health View

Occasionally, a preprocessing step might fail (e.g., a PDF might be corrupted, or a language detection model might stumble on a highly mixed-language text).

You don't need to stare at the upload progress bar. You can close the upload dialog and check on your documents later using the **Document Health View**.

- Accessed via the left navigation bar under **Tools \> Document Health**, this view shows exactly which preprocessing steps succeeded or failed for every document, and allows you to retry them.
- _(Learn more in the [Document Health View Guide](tools/health-view.md))._
