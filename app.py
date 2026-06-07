import os
import json
import uuid
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# --- CONFIG LOADING HELPERS ---
def load_config():
    with open('config.json', 'r') as f:
        return json.load(f)

@app.context_processor
def inject_navigation():
    config = load_config()
    return dict(
        nav_links=config.get("NAV_LINKS", []),
        app_title=config.get("APP_TITLE", "Home App")
    )

# --- GENERIC STORAGE HELPERS ---
def load_json_file(filename):
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return [] if filename.endswith('s.json') else {}

def save_json_file(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=4)

# --- INDEX HOME PAGE ---
@app.route('/')
def index():
    config = load_config()
    page_title = config.get("INDEX_TITLE", "Home")
    description = config.get("INDEX_DESCRIPTION", "")
    
    cards = []
    for key, val in config.get("MODULE_PAGES", {}).items():
        cards.append({"title": f"🥊 {val['title']}", "description": val["description"], "url": f"/page/{key}", "color": val.get("accent_color", "primary")})
    for key, val in config.get("COLLECTION_PAGES", {}).items():
        cards.append({"title": f"⏱️ {val['title']}", "description": val["description"], "url": f"/collection/{key}", "color": val.get("accent_color", "danger")})
    for key, val in config.get("NOTE_PAGES", {}).items():
        cards.append({"title": val["title"], "description": val["description"], "url": f"/manage/{key}", "color": val.get("accent_color", "success")})

    return render_template('index.html', index_title=page_title, description=description, cards=cards)

# --- 1. THE GENERIC LIST COMPONENT ---
@app.route('/page/<module_key>', methods=['GET', 'POST'])
def generic_list(module_key):
    config = load_config()
    module_conf = config.get("MODULE_PAGES", {}).get(module_key)
    if not module_conf:
        return "List module configuration not found.", 404

    db_file = module_conf["db_file"]
    cat_file = module_conf["categories_file"]

    if request.method == 'POST':
        category = request.form.get('category', '').strip()
        subcategory = request.form.get('subcategory', '').strip()
        raw_url = request.form.get('url', '').strip()
        is_video = request.form.get('is_video') == 'true'

        # Clean & transform YouTube URL if checked
        if is_video and ("youtube.com" in raw_url or "youtu.be" in raw_url):
            if "watch?v=" in raw_url:
                video_id = raw_url.split("watch?v=")[1].split("&")[0]
                raw_url = f"https://www.youtube.com/embed/{video_id}"
            elif "youtu.be/" in raw_url:
                video_id = raw_url.split("youtu.be/")[1].split("?")[0]
                raw_url = f"https://www.youtube.com/embed/{video_id}"

        new_item = {
            "id": str(uuid.uuid4()),
            "category": category,
            "subcategory": subcategory,
            "title": request.form.get('title'),
            "description": request.form.get('description'),
            "url": raw_url,
            "is_video": is_video  # Save flag to JSON
        }
        
        items = load_json_file(db_file)
        items.append(new_item)
        save_json_file(db_file, items)
        
        cats = load_json_file(cat_file)
        if not any(c.get('category').lower() == category.lower() and c.get('subcategory').lower() == subcategory.lower() for c in cats):
            if category and subcategory:
                cats.append({"category": category, "subcategory": subcategory})
                save_json_file(cat_file, cats)
                
        return redirect(url_for('generic_list', module_key=module_key))

    items = load_json_file(db_file)
    
    updated = False
    for item in items:
        if isinstance(item, dict) and "id" not in item:
            item["id"] = str(uuid.uuid4())
            updated = True
    if updated:
        save_json_file(db_file, items)

    cats_data = load_json_file(cat_file)
    unique_cats = sorted(list(set(c['category'] for c in cats_data if 'category' in c)))
    unique_subcats = sorted(list(set(c['subcategory'] for c in cats_data if 'subcategory' in c)))

    return render_template(
        'list.html',
        module_key=module_key,
        conf=module_conf,
        items_list=items,
        categories=unique_cats,
        subcategories=unique_subcats
    )

@app.route('/page/<module_key>/delete', methods=['POST'])
def delete_list_item(module_key):
    config = load_config()
    module_conf = config.get("MODULE_PAGES", {}).get(module_key)
    if module_conf:
        item_id = request.form.get('item_id')
        items = load_json_file(module_conf["db_file"])
        items = [i for i in items if isinstance(i, dict) and i.get('id') != item_id]
        save_json_file(module_conf["db_file"], items)
    return redirect(url_for('generic_list', module_key=module_key))

@app.route('/page/<module_key>/edit', methods=['POST'])
def edit_list_item(module_key):
    config = load_config()
    module_conf = config.get("MODULE_PAGES", {}).get(module_key)
    if module_conf:
        item_id = request.form.get('item_id')
        items = load_json_file(module_conf["db_file"])
        category = request.form.get('category', '').strip()
        subcategory = request.form.get('subcategory', '').strip()
        raw_url = request.form.get('url', '').strip()
        is_video = request.form.get('is_video') == 'true'

        # Clean & transform YouTube URL if checked during edit
        if is_video and ("youtube.com" in raw_url or "youtu.be" in raw_url):
            if "watch?v=" in raw_url:
                video_id = raw_url.split("watch?v=")[1].split("&")[0]
                raw_url = f"https://www.youtube.com/embed/{video_id}"
            elif "youtu.be/" in raw_url:
                video_id = raw_url.split("youtu.be/")[1].split("?")[0]
                raw_url = f"https://www.youtube.com/embed/{video_id}"
        
        for i, item in enumerate(items):
            if isinstance(item, dict) and item.get('id') == item_id:
                items[i] = {
                    "id": item_id,
                    "title": request.form.get('title'),
                    "category": category,
                    "subcategory": subcategory,
                    "url": raw_url,
                    "description": request.form.get('description'),
                    "is_video": is_video
                }
                break
        save_json_file(module_conf["db_file"], items)
    return redirect(url_for('generic_list', module_key=module_key))


# --- 2. THE GENERIC COLLECTION COMPONENT ---
@app.route('/collection/<collection_key>', methods=['GET', 'POST'])
def generic_collection(collection_key):
    config = load_config()
    col_conf = config.get("COLLECTION_PAGES", {}).get(collection_key)
    if not col_conf:
        return "Collection configuration not found.", 404

    db_file = col_conf["db_file"]
    source_key = col_conf["source_module"]
    source_conf = config.get("MODULE_PAGES", {}).get(source_key)

    if request.method == 'POST':
        chosen_ids = request.form.getlist('items')
        is_video = request.form.get('is_video') == 'true'
        
        new_collection = {
            "id": str(uuid.uuid4()),
            "name": request.form.get('name'),
            "description": request.form.get('description'),
            "drills": chosen_ids,
            "is_video": is_video
        }
        collections = load_json_file(db_file)
        collections.append(new_collection)
        save_json_file(db_file, collections)
        return redirect(url_for('generic_collection', collection_key=collection_key))

    all_source_items = load_json_file(source_conf["db_file"]) if source_conf else []
    raw_collections = load_json_file(db_file)
    
    item_map = {}
    for item in all_source_items:
        if isinstance(item, dict) and 'id' in item:
            item_map[str(item['id'])] = item

    hydrated_collections = []
    file_needs_update = False

    for c in raw_collections:
        if not isinstance(c, dict):
            continue
            
        if "id" not in c:
            c["id"] = str(uuid.uuid4())
            file_needs_update = True
            
        hydrated_items = []
        saved_ids = c.get("drills", c.get("items", []))
        if not isinstance(saved_ids, list):
            saved_ids = []
            
        inner_ids = []
        for ref_id in saved_ids:
            ref_id_str = str(ref_id).strip()
            inner_ids.append(ref_id_str)
            
            if ref_id_str in item_map:
                hydrated_items.append(item_map[ref_id_str])
            else:
                hydrated_items.append({
                    "id": ref_id_str,
                    "title": "Missing Item Link", 
                    "description": f"The item reference ID ({ref_id_str}) was removed.", 
                    "category": "Missing", 
                    "subcategory": "None", 
                    "url": "#"
                })
                
        hydrated_collections.append({
            "id": c.get("id"),
            "name": c.get("name", "Unnamed Collection"), 
            "description": c.get("description", ""), 
            "items": hydrated_items,
            "inner_ids": inner_ids,
            "is_video": c.get("is_video", False)  # Pass flag to template context
        })

    if file_needs_update:
        save_json_file(db_file, raw_collections)

    return render_template(
        'collection.html',
        collection_key=collection_key,
        conf=col_conf,
        collections_list=hydrated_collections,
        source_items=all_source_items
    )

@app.route('/collection/<collection_key>/edit', methods=['POST'])
def edit_collection(collection_key):
    config = load_config()
    col_conf = config.get("COLLECTION_PAGES", {}).get(collection_key)
    if col_conf:
        col_id = request.form.get('collection_id')
        collections = load_json_file(col_conf["db_file"])
        is_video = request.form.get('is_video') == 'true'
        
        for i, c in enumerate(collections):
            if isinstance(c, dict) and c.get('id') == col_id:
                collections[i] = {
                    "id": col_id,
                    "name": request.form.get('name'),
                    "description": request.form.get('description'),
                    "drills": request.form.getlist('items'),
                    "is_video": is_video
                }
                break
        save_json_file(col_conf["db_file"], collections)
    return redirect(url_for('generic_collection', collection_key=collection_key))

@app.route('/collection/<collection_key>/delete', methods=['POST'])
def delete_collection(collection_key):
    config = load_config()
    col_conf = config.get("COLLECTION_PAGES", {}).get(collection_key)
    if col_conf:
        col_id = request.form.get('collection_id')
        collections = load_json_file(col_conf["db_file"])
        collections = [c for c in collections if isinstance(c, dict) and c.get('id') != col_id]
        save_json_file(col_conf["db_file"], collections)
    return redirect(url_for('generic_collection', collection_key=collection_key))


# --- 3. THE GENERIC NOTE JOURNAL COMPONENT ---
@app.route('/manage/<pagetype>', methods=['GET', 'POST'])
def manage_page(pagetype):
    config = load_config()
    note_conf = config.get("NOTE_PAGES", {}).get(pagetype.lower())
    if not note_conf:
        return "Note setup not found.", 404

    filename = note_conf["db_file"]

    if request.method == 'POST':
        data = load_json_file(filename)
        if isinstance(data, list): 
            data = {}
        data['title'] = note_conf["title"]
        data['description'] = note_conf["description"]
        data['text'] = request.form.get('page_text', '')
        save_json_file(filename, data)
        return redirect(url_for('manage_page', pagetype=pagetype))

    data = load_json_file(filename)
    text_content = data.get('text', '') if isinstance(data, dict) else ""

    return render_template(
        'note.html',
        title=note_conf["title"],
        description=note_conf["description"],
        text_content=text_content,
        pagetype=pagetype,
        theme_color=note_conf.get("accent_color", "success")
    )

if __name__ == '__main__':
    host_ip = os.getenv("HOST", "0.0.0.0")
    port_num = int(os.getenv("PORT", 5050))
    debug_state = os.getenv("FLASK_DEBUG") == "1"
    app.run(host=host_ip, port=port_num, debug=debug_state)