import "dart:typed_data";

class AttachmentFile {
  const AttachmentFile({
    required this.name,
    required this.size,
    this.path,
    this.bytes,
  });

  final String name;
  final int size;
  final String? path;
  final Uint8List? bytes;

  bool get canUpload => path != null || bytes != null;
}
