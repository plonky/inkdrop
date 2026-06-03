#!/usr/bin/env python3

import argparse
import os
import subprocess
import xml.etree.ElementTree as ET
import zipfile

VERSION_NUMBER = "1.0.0"

HOSTUSER = 'root'
HOSTNAME = 'sarenity'

VALID_GENRES=["nonfiction", "fiction"]

parser = argparse.ArgumentParser(
                    prog="inkdrop",
                    description="Edits metadata and pushes books to library servers",
                    usage="inkdrop <flag> <file>",
        )

parser.add_argument('-l', '--list', action='store_true', help="list available genres")
parser.add_argument('filename', nargs='?')

args = parser.parse_args()

if args.list:
    print("------")
    print("Genres")
    print("------")
    for genre in VALID_GENRES:
        print(genre)
    exit()

if args.filename is None:
    parser.print_help()


FILE_NAME = str(args.filename)
EXT = FILE_NAME.split('.')[-1]

DC_NS = '{http://purl.org/dc/elements/1.1/}'
OPF_NS = '{http://www.idpf.org/2007/opf}'


IMPORTANT_TAGS = ['title', 'creator', 'language', 'subject']
BOOK_DATA = {
        'title': '',
        'author': '',
        'tags': [],
        'languages': []
        }

LANG_LINK = "https://en.wikipedia.org/wiki/IETF_language_tag#List_of_common_primary_language_subtags"

user_genre = ''
bad_input = False
while True:
    subprocess.run(['clear'])
    print("----------------")
    print("| Choose genre |")
    print("----------------")
    print()
    for index, genre in enumerate(VALID_GENRES):
        print(f"{index} - {genre}")
    if bad_input:
        print("Invalid input")
    else:
        print()
    user_genre = input("Genre: ")

    try:
        user_genre = int(user_genre)
        if user_genre < 0 or user_genre > len(VALID_GENRES) - 1:
            bad_input = True
            continue
        else:
            break
    except ValueError:
        bad_input = True
        continue

GENRE = VALID_GENRES[user_genre]

# DEBUG:
# print(f"selected genre: {genre}")

def populate_book_data(root):
    for element in root.findall('.//'):
        if any(key in element.tag for key in IMPORTANT_TAGS):
            if 'title' in element.tag:
                BOOK_DATA['title'] = element.text
            elif 'creator' in element.tag:
                BOOK_DATA['author'] = element.text
            elif 'subject' in element.tag:
                if element.text:
                    BOOK_DATA['tags'].append(element.text)
            elif 'language' in element.tag:
                BOOK_DATA['languages'].append(element.text)

def sneak_data(root):
    META_NS = None
    for element in root.findall('.//'):
        if 'metadata' in element.tag:
            META_NS = element
    
    if META_NS is None:
        print("Could not find META namespace in xml root. Exiting")
        exit(1)

    TAGS_TO_DELETE = IMPORTANT_TAGS + ['refines']
    to_remove = []
    
    # Gather data to remove
    for element in META_NS:
        if any(key in element.tag or key in element.attrib for key in TAGS_TO_DELETE):
            to_remove.append(element)

    # Remove old data
    for tag in to_remove:
        #print(f"Removing: {tag.tag}: {tag.text}, {tag.attrib}")
        META_NS.remove(tag)

    # Replace old data with new from BOOK_DATA
    for data in BOOK_DATA:
        match data:
            case "title":
                ET.SubElement(META_NS, f'{DC_NS}title').text = BOOK_DATA[data]

            case "author":
                for author in BOOK_DATA[data].split(' & '):
                    ET.SubElement(META_NS, f'{DC_NS}creator').text = author

            case "tags":
                for tag in BOOK_DATA[data]:
                    ET.SubElement(META_NS, f'{DC_NS}subject').text = tag

            case "languages":
                for language in BOOK_DATA[data]:
                    ET.SubElement(META_NS, f'{DC_NS}language').text = language

            # TODO: Maybe make the text not say None. Though some of 
            # my testing books also have default as 'none' or 'None'
            # alreaady, so just a cosmetic thing
            case "author sort":
                for author in BOOK_DATA[data].split(' & '):
                    ET.SubElement(META_NS, f'{OPF_NS}meta', {'name':'calibre:author_sort_map', 'content':f'{author}'})

            case "title sort":
                ET.SubElement(META_NS, f'{OPF_NS}meta', {'name': 'calibre:title_sort', 'content':f'{BOOK_DATA['title sort']}'})
    # DEBUG:
    #for element in META_NS:
    #    print(element.tag, element.text, element.attrib)

def pretty_print_metadata(enumeration: bool = False):
    if enumeration:
        for index, (key, value) in enumerate(BOOK_DATA.items()):
            if isinstance(value, list):
                print(f"{index} - {key.capitalize()}: {', '.join(value)}")
            else:
                print(f"{index} - {key.capitalize()}: {value}")
    else:
        for key, value in BOOK_DATA.items():
            if isinstance(value, list):
                print(f"{key.capitalize()}: {', '.join(value)}")
            else:
                print(f"{key.capitalize()}: {value}")

def menu_edit_metadata():
    user_editing = ''
    while user_editing not in ['n', 'no']:
        subprocess.run(['clear'])
        print("---//---//---//---//---//---")
        print(" Choose metadata to change ")
        print("---//---//---//---//---//---")
        print()

        pretty_print_metadata(True)

        print()
        print("Type n to save changes and continue")
        user_editing = input("")
        if user_editing.isdigit():
            index = int(user_editing)
            if index < len(BOOK_DATA) and index >= 0:
                if index == 0:
                    print()
                    print(f"Changing title")
                    title_input = input("New title: ")
                    if not title_input:
                        continue
                    BOOK_DATA['title'] = title_input

                elif index == 1:
                    print()
                    print(f"Changing author")
                    print(f"Note: Add a '&' between multiple authors")
                    author_input = input("New author(s): ")
                    if not author_input:
                        continue
                    BOOK_DATA['author'] = author_input

                elif index == 2:
                    print()
                    print(f"Changing tags")
                    print(f"Note: Add a ',' between individual tags")
                    tags_input = input("New tags: ")
                    if not tags_input:
                        continue
                    BOOK_DATA['tags'] = tags_input.split(', ')

                elif index == 3:
                    print()
                    print(f"Changing language")
                    print(f"Note: enter 2 letter ISO code. See here for more details: {LANG_LINK}\nLanguages separated by ','")
                    language_input = input("New languages: ")
                    if not language_input:
                        continue
                    BOOK_DATA['languages'] = language_input.split(', ')

            else:
                print("Invalid option")

        elif user_editing in ['n', 'no']:
            break

        else:
            print("Invalid option")

# TODO: I believe theres a bug if there is more than one "The"
# such as "The The Frankenstein"
def get_title_sort():
    PREFIXES = ['A', 'An', 'The']

    if not BOOK_DATA['title']:
        return
    
    leading_word = BOOK_DATA['title'].split()[0]

    if leading_word in PREFIXES:
        book_split = BOOK_DATA['title'].split()
        first_word = book_split.pop(0)
        BOOK_DATA['title sort'] = ' '.join(book_split)
        BOOK_DATA['title sort'] += (', ' + first_word)
    else:
        BOOK_DATA['title sort'] = BOOK_DATA['title']


def get_author_sort():
    if not BOOK_DATA['author']:
        return

    list_of_authors = BOOK_DATA['author']
    final_list = []
    if '&' in BOOK_DATA['author']:
        list_of_authors = BOOK_DATA['author'].split(' & ')
    else:
        list_of_authors = [BOOK_DATA['author']]

    for author in list_of_authors:
        author_split = author.split()
        if len(author_split) == 1:
            final_list.append(author)
            continue
        last_name = author_split.pop(-1) + ','
        author_split.insert(0, last_name)
        final_list.append(' '.join(author_split))

    BOOK_DATA['author sort'] = ' & '.join(final_list)

    # TODO: maybe make this capitalization a flag so people can choose?
    #def capitalize_relevant_data():
    #    for key in BOOK_DATA:
    #        if key != 'tags' and key != 'languages':
    #            BOOK_DATA[key] = BOOK_DATA[key].capitalize()
    #            print()

# Open book
with zipfile.ZipFile(FILE_NAME, "r") as zip:
    #Open metadata file
    with zip.open('META-INF/container.xml') as file:
        # Get binary string xml
        METAINF = file.read()

        # Decode binary string
        decoded = METAINF.decode('utf-8')

        # Convert binary string to ET's 'Element' object

        # TODO: Fix opf namespace not appearing. dc does though
        ET.register_namespace('', f'{DC_NS}')
        ET.register_namespace('opf', f'{OPF_NS}')
        root = ET.fromstring(decoded)

        # Search for and capture the path where the metadata lives
        path_of_metadata = ''
        for element in root.findall('.//'):
            full_path = element.get('full-path')
            if full_path is not None:
                path_of_metadata = full_path

    # DEBUG
    # print(f"Path of metadata: {path_of_metadata}")

    # Find and pull out metadata using path
    with zip.open(path_of_metadata) as file:
        OPF = file.read()
        decoded = OPF.decode('utf-8')
        root = ET.fromstring(decoded)
        
        populate_book_data(root)

    subprocess.run(['clear'])
    print("Current metadata:\n")
    print(f"Title      : {BOOK_DATA['title']}")
    print(f"Author     : {BOOK_DATA['author']}")
    print(f"Tags       : {', '.join(BOOK_DATA['tags'])}")
    print(f"Language   : {', '.join(BOOK_DATA['languages'])}")

    user_input_edit = input("\nChange metadata first? [Y/n] ").lower()

    match user_input_edit:
        case '' | 'y' | 'yes':
            menu_edit_metadata()
            subprocess.run(['clear'])
            print("-----------------")
            print("| Changes saved |")
            print("-----------------\n")

            get_title_sort()
            get_author_sort()
            pretty_print_metadata()

        case 'n' | 'no':
            get_title_sort()
            get_author_sort()
            print('Not editing. Moving on...')

        case _:
            print("Invalid option.")
            exit()

    sneak_data(root)

    modified_opf = ET.tostring(root, encoding='unicode', xml_declaration=True)

    DIRECTORY = f'{BOOK_DATA['author sort']}'
    NEW_FILE = f'{BOOK_DATA['title']}.{EXT}'

    os.makedirs(DIRECTORY, exist_ok=True)

    with zipfile.ZipFile(f'./{DIRECTORY}/{NEW_FILE}', 'w') as new_book:
        for filename in zip.namelist():
            if filename == path_of_metadata:
                new_book.writestr(filename, modified_opf)
            else:
                new_book.writestr(filename, zip.read(filename))

def cmd(args):
    subprocess.run(args, check=True, capture_output=False)


tar_cmd = ['tar', 'czf', f'{DIRECTORY}.tar.gz', f'{DIRECTORY}']
cmd(tar_cmd)

scp_cmd = ['scp', f'{DIRECTORY}.tar.gz', f'{HOSTUSER}@{HOSTNAME}:/tmp/{DIRECTORY}.tar.gz']
cmd(scp_cmd)

print(f"Connecting to host {HOSTNAME}...")

cmd(['ssh', 'sarenity', f'pct push 109 "/tmp/{DIRECTORY}.tar.gz" "/tmp/{DIRECTORY}.tar.gz"'])
cmd(['ssh', 'sarenity', f'pct exec 109 -- mkdir -p "/home/kavita/books/{GENRE}"'])
cmd(['ssh', 'sarenity', f'pct exec 109 -- tar xzf "/tmp/{DIRECTORY}.tar.gz" -C "/home/kavita/books/{GENRE}"'])
cmd(['ssh', 'sarenity', f'pct exec 109 -- rm "/tmp/{DIRECTORY}.tar.gz"'])


cmd(['rm', '-rf', f'{DIRECTORY}', f'{DIRECTORY}.tar.gz'])

cmd(['rm', f'{FILE_NAME}'])

print(f'File transfer complete')


