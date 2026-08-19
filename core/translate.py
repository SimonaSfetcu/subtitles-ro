import re
import json
import time
import urllib.request
import urllib.parse

from core.utils import logger


SEPARATOR = "\n###\n"
BATCH_SIZE = 15


#parse the srt file and return a list of (index, timing, text) tuples
def one_parse_srt(input_path):
    with open(input_path, "r", encoding="utf-8") as f:
        raw = f.read()

    #use a regex to capture the index, timing and text of each subtitle block
    block_re = re.compile(
        r"(\d+)\s*\n"
        r"(\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3})\s*\n"
        r"([\s\S]+?)(?=\n\n|\Z)",
        re.MULTILINE,
    )

    blocks = [(m.group(1), m.group(2), m.group(3).strip()) for m in block_re.finditer(raw)]

    logger.debug(f"Parsed {len(blocks)} subtitle blocks from SRT")
    return blocks


#call the google translate free endpoint and return the translated text
def two_call_translate(text, src, tgt):
    url = (
        "https://translate.googleapis.com/translate_a/single"
        f"?client=gtx&sl={src}&tl={tgt}&dt=t&q={urllib.parse.quote(text)}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read().decode("utf-8"))
        return "".join(part[0] for part in data[0] if part[0])
    except Exception as e:
        logger.warning(f"Translation API call failed: {e}")
        return None


#rebuild a valid srt string from a list of (index, timing, text) tuples
def three_build_srt(blocks):
    return "\n\n".join(f"{idx}\n{timing}\n{text}" for idx, timing, text in blocks) + "\n"


#translate an english srt file to romanian and save the result to the output path
def translate_srt(input_path, output_path, log):
    #parse the srt into blocks
    blocks = one_parse_srt(input_path)

    if len(blocks) == 0:
        log("No subtitle blocks found in SRT", "error")
        return False

    log(f"Translating {len(blocks)} subtitle blocks to Romanian...")
    logger.info(f"Starting translation, total blocks: {len(blocks)}, batch size: {BATCH_SIZE}")

    translated_blocks = []
    batch_num = 0

    for i in range(0, len(blocks), BATCH_SIZE):
        batch_num += 1
        chunk = blocks[i:i + BATCH_SIZE]

        #flatten multi-line text and join the batch with a separator
        texts = [b[2].replace("\n", " ") for b in chunk]
        joined = SEPARATOR.join(texts)

        #send this batch to the translation api
        result = two_call_translate(joined, "en", "ro")

        if result:
            #split the translated result back into individual parts
            parts = [p.strip() for p in result.split("###")]
        else:
            #if the api call failed keep the original english text for this batch
            parts = texts
            log(f"Translation failed for batch {batch_num}, keeping originals", "warning")

        #add the translated blocks, falling back to the original if a part is missing
        for j, (idx, timing, _) in enumerate(chunk):
            text = parts[j] if j < len(parts) else texts[j]
            translated_blocks.append((idx, timing, text))

        #log progress every 60 blocks so the user knows it is still working
        done = min(i + BATCH_SIZE, len(blocks))
        if done % 60 == 0:
            log(f"  {done}/{len(blocks)} blocks translated...")

        logger.debug(f"Batch {batch_num} done, translated so far: {len(translated_blocks)}")

        #small delay to avoid hitting the free endpoint too fast
        time.sleep(0.2)

    #write the translated srt to the output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(three_build_srt(translated_blocks))

    logger.info(f"Translation complete, output saved to: {output_path}")
    log("Translation complete", "success")
    return True
