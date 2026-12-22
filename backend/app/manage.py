"""Create or recover staff accounts from a private, trusted terminal."""
import argparse, getpass, uuid, os, sys
from .db import Database
from .security import password_hash, valid_username
from .mfa import cipher, new_seed, encrypt_seed, matching_step

def enroll(box):
    if not sys.stdin.isatty():raise SystemExit('MFA enrollment requires a private interactive terminal')
    seed=new_seed()
    print('Authenticator: time-based, 6 digits, 30 seconds, SHA-1. Enter this secret manually:')
    print(seed)
    code=getpass.getpass('Confirm current authenticator code: ')
    step=matching_step(seed,code)
    if step is None:raise SystemExit('Invalid code; nothing saved')
    return encrypt_seed(box,seed),step

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('username');parser.add_argument('--role',choices=['admin','operator'],default='operator')
    parser.add_argument('--reset-mfa',action='store_true',help='Replace MFA seed and invalidate all sessions (requires trusted operator)')
    parser.add_argument('--disable',action='store_true',help='Disable account and revoke sessions')
    args=parser.parse_args()
    if args.reset_mfa and args.disable:parser.error('Choose a single operation')
    username=valid_username(args.username)
    key=os.environ.get('MFA_ENCRYPTION_KEY','')
    if os.getenv('APP_ENV')=='production' and not key:raise SystemExit('MFA_ENCRYPTION_KEY required')
    box=cipher(key) if key else None
    db=Database(os.environ.get('DATABASE_URL','sqlite:///./private-data/caspian.db'))
    if os.getenv('APP_ENV')=='production':
        if not db.pg:raise SystemExit('Production staff management requires PostgreSQL')
    else:db.init()
    if args.reset_mfa or args.disable:
        with db.connection() as c:
            user=db.query(c,'SELECT id FROM staff WHERE username=?',(username,)).fetchone()
        if not user:raise SystemExit('Account not found')
        if args.reset_mfa:
            if not box:raise SystemExit('MFA_ENCRYPTION_KEY required')
            encrypted,step=enroll(box)
        with db.connection() as c:
            if args.disable:db.query(c,'UPDATE staff SET active=0 WHERE id=?',(user['id'],))
            else:db.query(c,'INSERT INTO staff_mfa VALUES(?,?,?) ON CONFLICT(staff_id) DO UPDATE SET encrypted_seed=excluded.encrypted_seed,last_step=excluded.last_step',(user['id'],encrypted,step))
            db.query(c,'DELETE FROM sessions WHERE staff_id=?',(user['id'],))
        print('Account updated; all sessions revoked.')
        return
    pw=getpass.getpass('Password (minimum 14 characters): ')
    if pw!=getpass.getpass('Repeat password: '):raise SystemExit('Passwords do not match')
    hashed=password_hash(pw)
    factor=enroll(box) if box else None
    uid=str(uuid.uuid4())
    with db.connection() as c:
        db.query(c,'INSERT INTO staff(id,username,password_hash,role) VALUES(?,?,?,?)',(uid,username,hashed,args.role))
        if factor:db.query(c,'INSERT INTO staff_mfa VALUES(?,?,?)',(uid,*factor))
    print('Staff account created. If enrolled, wait for the next authenticator code.')
if __name__=='__main__':main()
