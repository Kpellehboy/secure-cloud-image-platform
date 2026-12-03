from app.services.local_storage import LocalStorage


def test_save_and_retrieve_image(tmp_path):
    storage = LocalStorage(upload_dir=str(tmp_path))

    image_id = "testimage123"
    image_content = b"sample-image-content"

    saved_id = storage.save(
        image_id=image_id,
        content=image_content,
        extension=".png",
    )

    retrieved_content = storage.get(image_id)

    assert saved_id == image_id
    assert retrieved_content == image_content


def test_reject_invalid_extension(tmp_path):
    storage = LocalStorage(upload_dir=str(tmp_path))

    try:
        storage.save(
            image_id="testimage123",
            content=b"sample",
            extension=".pdf",
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass