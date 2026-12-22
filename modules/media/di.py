from dishka import Provider, Scope, provide

from core.storage import IS3Client
from modules.media.application.use_cases.get_upload_image import GetUploadImageUseCase
from modules.media.application.use_cases.presign_upload import PresignUploadUseCase


class MediaProvider(Provider):
    """Dishka provider for the media upload domain."""

    @provide(scope=Scope.REQUEST)
    def presign_upload_uc(self, s3_client: IS3Client) -> PresignUploadUseCase:
        return PresignUploadUseCase(s3_client)

    @provide(scope=Scope.REQUEST)
    def get_upload_image_uc(self, s3_client: IS3Client) -> GetUploadImageUseCase:
        return GetUploadImageUseCase(s3_client)
