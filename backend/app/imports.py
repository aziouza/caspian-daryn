"""Bounded XLSX preflight. Never extract members to disk."""
import io, zipfile
from xml.parsers import expat

MAX_EXPANDED = 30 * 1024 * 1024
MAX_MEMBERS = 200
MAX_ROWS = 501
MAX_COLUMNS = 8

def reject_dtd(*args):
    raise ValueError('DTD and external XML entities forbidden')

def validate_xlsx(body):
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        entries=archive.infolist()
        if len(entries)>MAX_MEMBERS or sum(i.file_size for i in entries)>MAX_EXPANDED:
            raise ValueError('Expanded workbook too large')
        names=[i.filename for i in entries]
        if len(set(names))!=len(names) or '[Content_Types].xml' not in names:
            raise ValueError('Invalid workbook archive')
        total=0
        for entry in entries:
            name=entry.filename.lower()
            if entry.flag_bits & 1 or 'vbaproject' in name:
                raise ValueError('Encrypted or macro workbook not accepted')
            if not name.endswith(('.xml','.rels')):
                continue
            parser=expat.ParserCreate()
            parser.StartDoctypeDeclHandler=reject_dtd
            parser.EntityDeclHandler=reject_dtd
            parser.ExternalEntityRefHandler=reject_dtd
            with archive.open(entry) as stream:
                while True:
                    chunk=stream.read(65536)
                    if not chunk:break
                    total+=len(chunk)
                    if total>MAX_EXPANDED:raise ValueError('Expanded workbook too large')
                    parser.Parse(chunk,False)
                parser.Parse(b'',True)
