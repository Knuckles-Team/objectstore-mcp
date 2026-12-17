"""What Object Store provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
)
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Browse, copy, upload and download files in S3-compatible, Google Cloud, Azure "
        "or local object storage, with deletes limited to what you ask for."
    ),
    asks=(
        "List the buckets in my default store and show what is under the reports/ prefix of the backups bucket.",
        "Upload ./build.zip to the releases bucket and give me a link that works for one hour.",
        "Turn on versioning for the media bucket and expire objects under tmp/ after 30 days.",
    ),
    example=ProfileExample(
        tool="objectstore_list_stores",
        arguments={},
        text="Returns the named stores you may use with their backend and endpoint; nothing is changed.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Stores",
            can_do="List the configured stores and report which optional features each backend supports.",
            tools=("objectstore_list_stores", "objectstore_capabilities"),
        ),
        ProfilePurpose(
            purpose="Buckets",
            can_do="List, inspect, create and delete buckets (deleting needs an empty bucket).",
            tools=(
                "objectstore_list_buckets",
                "objectstore_bucket_exists",
                "objectstore_bucket_info",
                "objectstore_create_bucket",
                "objectstore_delete_bucket",
            ),
        ),
        ProfilePurpose(
            purpose="Objects",
            can_do="List, read, write, copy, move and delete single objects, delete by prefix (dry run by default) and make presigned links.",
            tools=(
                "objectstore_list_objects",
                "objectstore_get_object",
                "objectstore_put_object",
                "objectstore_head_object",
                "objectstore_copy_object",
                "objectstore_move_object",
                "objectstore_delete_object",
                "objectstore_delete_objects_by_prefix",
                "objectstore_presigned_url",
            ),
        ),
        ProfilePurpose(
            purpose="Metadata and tags",
            can_do="Read and replace the user metadata and the tags of an object.",
            tools=(
                "objectstore_get_object_metadata",
                "objectstore_set_object_metadata",
                "objectstore_*_object_tags",
            ),
        ),
        ProfilePurpose(
            purpose="File transfers",
            can_do="Upload or download whole files and directories between local disk and a bucket, within a size cap.",
            tools=(
                "objectstore_upload_file",
                "objectstore_download_file",
                "objectstore_upload_directory",
                "objectstore_download_prefix",
            ),
        ),
        ProfilePurpose(
            purpose="Lifecycle and versioning",
            can_do="Read and change a bucket's expiry rules and whether it keeps old versions of objects.",
            tools=(
                "objectstore_*_bucket_lifecycle",
                "objectstore_*_bucket_versioning",
            ),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Mirror buckets and object metadata into the knowledge graph.",
            tools=("objectstore_ingest_*",),
        ),
    ),
    settings=(
        ProfileSetting(
            name="OBJECTSTORE_STORES",
            required=False,
            meaning="JSON map of store names to backend and connection settings; a local filesystem store always exists.",
            example='{"minio": {"backend": "s3", "endpoint": "https://minio.example.com"}}',
        ),
        ProfileSetting(
            name="OBJECTSTORE_DEFAULT_STORE",
            required=False,
            meaning="The store used when a call names none.",
        ),
        ProfileSetting(
            name="OBJECTSTORE_FS_ROOT",
            required=False,
            meaning="Folder that holds the local filesystem store.",
        ),
        ProfileSetting(
            name="OBJECTSTORE_MAX_TRANSFER_BYTES",
            required=False,
            meaning="Largest file the transfer tools will move.",
        ),
        ProfileSetting(
            name="OBJECTSTORE_MAX_LIST_KEYS",
            required=False,
            meaning="Most keys one listing returns.",
        ),
    ),
)

DECLARATION = ConnectorDeclaration(
    title="Object Store",
    profile=PROFILE,
    capabilities=(
        CapabilityClaim(id="files", tool="objectstore_get_object"),
    ),
)
