"""Create staff accounts using a private terminal, never environment passwords."""
import argparse, getpass, uuid, os
from .db import Database
from .security import password_hash, valid_username

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('username');parser.add_argument('--role',choices=['admin','operator'],default='operator')
    args=parser.parse_args()
    username=valid_username(args.username)
    pw=getpass.getpass('Password (minimum 14 characters): ')
    if pw!=getpass.getpass('Repeat password: '):raise SystemExit('Passwords do not match')
    hashed=password_hash(pw)
    db=Database(os.environ.get('DATABASE_URL','sqlite:///./private-data/caspian.db'));db.init()
    with db.connection() as c:db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(str(uuid.uuid4()),username,hashed,args.role))
    print('Staff account created; no default credentials.')
if __name__=='__main__':main()
