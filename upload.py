import argparse
import os.path

import httplib2
import random
import time

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

import oauth2client
from oauth2client.client import flow_from_clientsecrets
from oauth2client.file import Storage
from oauth2client.tools import run_flow

from metadata import Metadata

APP_DATA_FILE = 'yt-client.json'
SCOPES = ['https://www.googleapis.com/auth/youtube', 'https://www.googleapis.com/auth/youtube.upload']
YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"
RETRIABLE_STATUS_CODES = [500, 502, 503, 504]
RETRIABLE_EXCEPTIONS = (httplib2.HttpLib2Error, IOError)
MAX_RETRIES = 10


def get_authenticated_service(args):
    folder = os.path.dirname(__file__)
    flow = flow_from_clientsecrets(os.path.join(folder, APP_DATA_FILE), scope=SCOPES, message='Missing credentials')

    storage = Storage(os.path.join(folder, 'oauth.json'))
    credentials = storage.get()

    if credentials is None or credentials.invalid:
        credentials = run_flow(flow, storage, flags=args)

    return build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, http=credentials.authorize(httplib2.Http()))


def upload(youtube, filename: str, metadata: Metadata) -> str:
    body=dict(
        snippet=dict(
            title=metadata.title,
            description=metadata.description,
            tags=metadata.tags,
            categoryId="20", # Gaming category
            defaultLanguage="en",
            defaultAudioLanguage="en"
        ),
        status=dict(
            privacyStatus="private" # Upload videos as private so they can be checked and then published/scheduled
        ),
        recordingDetails=dict(
            recordingDate=metadata.date
        )
    )

    insert_request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=MediaFileUpload(filename, chunksize=-1, resumable=True)
    )

    response = None
    error = None
    retry = 0
    while response is None:
        try:
            print("Uploading file...")
            status, response = insert_request.next_chunk()
            if response is not None:
                if 'id' in response:
                    print(f"Video id '{response['id']}' was successfully uploaded.")
                    return response['id']
                else:
                    raise RuntimeError(f'The upload failed with an unexpected response: {response}')
        except HttpError as e:
            if e.resp.status in RETRIABLE_STATUS_CODES:
                error = f'A retriable HTTP error {e.resp.status} occurred:\n{e.content}'
            else:
                raise
        except RETRIABLE_EXCEPTIONS as e:
            error = "A retriable error occurred: %s" % e

        if error is not None:
            print(error)
            retry += 1
            if retry > MAX_RETRIES:
                raise RuntimeError('Max retries exceeded')

            max_sleep = 2 ** retry
            sleep_seconds = random.random() * max_sleep
            print(f'Retrying in {sleep_seconds} seconds...')
            time.sleep(sleep_seconds)


def set_thumbnail(service, video_id: str, file: str) -> None:
    service.thumbnails().set(videoId=video_id, media_body=file).execute()


if __name__ == "__main__":
    argparser = argparse.ArgumentParser(
        description='Automatically process and upload stream archives',
        parents=[oauth2client.tools.argparser]
    )
    argparser.add_argument('video')
    argparser.add_argument('thumbnail')
    argparser.add_argument('metadata')
    args = argparser.parse_args()

    video = args.video
    thumbnail = args.thumbnail
    metadata = Metadata(args.metadata)

    youtube = get_authenticated_service(args)
    id = upload(youtube, video, metadata)
    set_thumbnail(youtube, id, thumbnail)