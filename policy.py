"""Shared decision vocabulary. Preferences and previous approvals never grant access."""
RULES = {
    'local': ('preflight', 'discover', 'intent', 'summary', 'plan-files', 'bundle'),
    'ask': ('provider', 'download', 'cloud-plan', 'transfer', 'install', 'start', 'monitor'),
    'explicit': ('public-route', 'admin-socket', 'downtime', 'restore', 'access-change', 'update', 'rollback',
                 'inspect', 'save', 'refresh', 'switch'),
    'owner-only': ('payment', 'login', 'cloud-apply', 'dns-change', 'delete', 'permission-grant'),
}


def decision(action):
    return next((group for group, actions in RULES.items() if action in actions), 'blocked')


def require(action, approvals):
    rule = decision(action)
    if rule == 'local':
        return
    if rule in ('blocked', 'owner-only') or action not in approvals:
        raise ValueError(f'PAUSED: {action} ({rule}). Confirm the exact scope before proceeding.')


def authorize(args):
    approvals = getattr(args, 'approve', [])
    if args.command == 'switch-host':
        require('switch', approvals)
    if args.command == 'adopt' and args.operation != 'list':
        if args.container:
            require('inspect', approvals)
        if args.operation in ('save', 'refresh'):
            require(args.operation, approvals)
    if args.command in ('provider', 'assist'):
        require('provider', approvals)
        if args.temporary:
            require('download', approvals)
    if args.command == 'cloud-plan':
        require('cloud-plan', approvals)
    if args.command == 'bundle':
        if args.hook:
            require('public-route', approvals)
        if 'portainer' in args.app:
            require('admin-socket', approvals)
