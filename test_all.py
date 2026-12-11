#!/usr/bin/env python3

import atexit
import json
import os
import pytest
import shutil
import subprocess
import testinfra


#
# Test entities
#

repo = {
    'files': [
        'ansible.cfg',  # 1.6
        'infra.yaml',  # 1.6
        'roles/init/tasks/main.yaml',  # 1.6
    ],
}

all_servers = {
    'addresses_resolvable': [
        '__my_vms__',  # 5.6
        'taltech.ee',  # 5.6
    ],
    'files': [
      '/home/backup/.ssh/id_rsa.pub:::',  # 9.2
      '/home/backup/.ssh/known_hosts:backup:backup:644',  # 9.3
    ],
    'users': [],
}

db_servers = {
    'files': [],
    'mysql_metrics': [],
    'process_sockets': [],
    'services': [],
}

grafana_servers = {
    'files': [],
}

prometheus_servers = {
    'file_patterns_missing': [],
    'nginx_metrics': [],
    'process_sockets': [],
    'services': [],
}

web_servers = {
    'file_patterns_missing': [],
    'files': [],
    'html_patterns': [],
    'nginx_metrics': [],
    'process_sockets': [],
    'services': [],
}

lab = int(os.environ.get('LAB', 15))

if lab == 2:
    web_servers['files'].append('/usr/bin/nginx:::')
    web_servers['html_patterns'].append('Welcome to nginx!')  # 2.4

if lab >= 2:
    repo['files'] += [
        'roles/nginx/tasks/main.yaml',  # 2.4
        'run-tests.sh',  # 2.5
    ]

if lab == 3:
    repo['files'] += [
        'roles/nginx/files/default',  # 3.5
        'roles/uwsgi/files/agama.ini',  # 3.3
    ]

    web_servers['files'].append('/etc/uwsgi/apps-enabled/agama.ini:::')  # 3.3

if lab >= 3:
    repo['files'].append('roles/agama/tasks/main.yaml')  # 3.2

    web_servers['files'].append('/opt/agama/agama.py:::')  # 3.2
    web_servers['html_patterns'].append('v0.3 running on')  # 3.5

if 11 >= lab >= 3:
    repo['files'].append('roles/uwsgi/tasks/main.yaml')  # 3.3

if 12 >= lab >= 3:
    web_servers['files'].append('/etc/nginx/sites-enabled/default:root:root:644')  # 3.5

if lab >= 4:
    repo['files'] += [
        'group_vars/all.yaml',  # 4.5
        'roles/mysql/tasks/main.yaml',  # 4.3
    ]

    db_servers['files'].append('/etc/mysql/mysql.conf.d/override.cnf:::')  # 4.4
    db_servers['process_sockets'].append('mysqld@tcp://0.0.0.0:3306')  # 4.4
    db_servers['services'].append('mysql')  # 4.3

if 11 >= lab >= 4:
    web_servers['files'].append('/etc/uwsgi/apps-enabled/agama.ini:agama::400')  # 4.9

if lab >= 5:
    repo['files'].append('roles/bind/tasks/main.yaml')  # 5.2

if 11 >= lab >= 5:
    web_servers['file_patterns_missing'].append('/etc/uwsgi/apps-enabled/agama.ini:192.168.4')  # 5.7

if lab >= 6:
    repo['files'] += [
        'docs/prom_queries.txt',  # 6.5
        'roles/prometheus/tasks/main.yaml',  # 6.2
    ]

    prometheus_servers['file_patterns_missing'] += [
        '/etc/default/prometheus:127.0.0',  # 6.2
        '/etc/prometheus/prometheus.yml:192.168.4',  # 6.2
    ]
    prometheus_servers['process_sockets'] += [
        'nginx@tcp://0.0.0.0:80',  # 6.3
        'prometheus@tcp://127.0.0.1:9090',  # 6.2
    ]
    prometheus_servers['services'] += [
        'nginx',  # 6.3
        'prometheus',  # 6.2
    ]

if lab >= 7:
    repo['files'] += [
        'roles/grafana/files/main.json',  # 7.7
        'roles/grafana/tasks/main.yaml',  # 7.4
    ]

    db_servers['files'].append('/var/lib/prometheus/.my.cnf:prometheus::400')  # 7.1
    db_servers['mysql_metrics'].append('mysql_up 1')  # 7.1
    db_servers['process_sockets'].append('prometheus-mysqld-exporter@tcp://0.0.0.0:9104')  # 7.1
    db_servers['services'].append('prometheus-mysqld-exporter')  # 7.1

    prometheus_servers['nginx_metrics'].append('nginx_up 1')  # 7.3
    prometheus_servers['process_sockets'] += [
        'nginx@tcp://127.0.0.1:8080',  # 7.3
        'prometheus-nginx-exporter@tcp://0.0.0.0:9113',  # 7.3
    ]
    prometheus_servers['services'].append('prometheus-nginx-exporter')  # 7.3

if 11 >= lab >= 7:
    grafana_servers['files'].append('/etc/grafana/grafana.ini:root:grafana:640')  # 7.4

if lab >= 8:
    repo['files'] += [
        'docs/slo.md',  # 8.5
        'roles/loki/tasks/main.yaml',  # 8.1
    ]

    all_servers['users'].append('alloy:adm')  # 8.2

if 11 >= lab >= 8:
    web_servers['files'].append('/var/log/uwsgi/app/agama.log:root:adm:640')  # 8.3

if lab >= 9:
    repo['files'].append('docs/backup_sla.md')  # 9.5

    all_servers['addresses_resolvable'].append('backup')  # 9.1
    all_servers['users'].append('backup:')  # 9.2

if lab >= 10:
    repo['files'] += [
        'docs/backup_restore.md',  # 10.5
        'roles/grafana/files/backups.json',  # 10.8
        'roles/loki/templates/backup-cron.j2',  # 10.7
        'roles/prometheus/templates/backup-cron.j2',  # 10.6
        'roles/mysql/templates/backup-cron.j2',  # 10.3
    ]

if lab >= 11:
    repo['files'].append('roles/grafana/files/mysql.json')  # 11.1

if lab >= 12:
    repo['files'].append('roles/docker/tasks/main.yaml')  # 12.1

    grafana_servers['files'] += [
        '/opt/grafana/grafana.ini:472:root:400',  # 12.4
        '/opt/grafana/provisioning/dashboards/default.yaml:::',  # 12.3
        '/opt/grafana/provisioning/dashboards/backups.json:::',  # 12.3
        '/opt/grafana/provisioning/dashboards/main.json:::',  # 12.3
        '/opt/grafana/provisioning/dashboards/mysql.json:::',  # 12.3
        '/opt/grafana/provisioning/datasources/default.yaml:::',  # 12.3
    ]

    web_servers['files'].append('/opt/agama/Dockerfile:::')  # 12.6

if lab >= 13:
    repo['files'] += [
        'roles/haproxy/tasks/main.yaml',
        'roles/keepalived/tasks/main.yaml',
    ]

if lab >= 15:
    repo['files'] += [
        'name.txt',
        'pre-exam.sh',
        'pre_exam.txt',
    ]


#
# Helper functions
#

def assert_file_does_not_contain(host, file_pattern):
    file, pattern = file_pattern.split(':')
    f = testinfra.get_host(f'ansible://{host}').file(file)
    assert not f.contains(pattern), f'{f} contains {pattern}'


def assert_file_does_not_exist(host, file):
    f = testinfra.get_host(f'ansible://{host}').file(file)
    assert not f.exists, f'{file} exists on {host}'


def assert_file_exists(host, file_owner_group_mode):
    file, owner, group, mode = file_owner_group_mode.split(':')
    f = testinfra.get_host(f'ansible://{host}').file(file)
    assert f.exists, f'{file} is missing on {host}'
    if owner:
        if owner.isdigit():
            assert f.uid == int(owner), f'{file} has wrong owner id: {f.uid}'
        else:
            assert f.user == owner, f'{file} has wrong owner: {f.user}'
    if group:
        assert f.group == group, f'{file} has wrong group: {f.group}'
    if mode:
        mode = int(mode, 8)
        assert f.mode == mode, f'{file} has wrong permissions; expected: {mode:o}'


def assert_mysql_user_exists(host, user, grants):
    h = testinfra.get_host(f'ansible://{host}')

    o = h.run("sudo mysql -Nse 'SELECT CONCAT(User, \"@\", Host) FROM mysql.user'").stdout
    assert user in o, f'MySQL user {user} is missing on {host}'

    o = h.run("sudo mysql -Nse 'SHOW GRANTS FOR %s'" % user.replace('%', '`%`')).stdout
    grant_str = o.splitlines()[-1].split(' TO ')[0].replace('GRANT ', '')
    assert grant_str == grants, f'MySQL user grants are wrong: {grant_str}, expected: {grants}'


def assert_mysql_user_missing(host, user):
    h = testinfra.get_host(f'ansible://{host}')

    o = h.run("sudo mysql -Nse 'SELECT CONCAT(User, \"@\", Host) FROM mysql.user'").stdout
    assert user not in o, f'MySQL user {user} is present on {host}'


def assert_process_is_listening(host, process_socket):
    process, socket = process_socket.split('@')
    h = testinfra.get_host(f'ansible://{host}')
    if '__ip__' in socket:
        ip_addr = h.interface('ens3').addresses[0]
        socket = socket.replace('__ip__', ip_addr)
    assert h.socket(socket).is_listening, f'{process} is not listening on {host} socket {socket}'
    if '127.0.0.1' in socket:
        # If checking for local interface, also ensure the process is not listening on the public one
        socket = socket.replace('127.0.0.1', '0.0.0.0')
        assert not h.socket(socket).is_listening, f'{process} is still listening on {host} socket {socket}'


def assert_prometheus_target_exists(host, target, count=1):
    m = f'prometheus_target_scrape_pool_targets{{scrape_job="{target}"}} {count}'
    assert_web_page_has_content(
        host,
        'http://localhost/prometheus/metrics',
        m,
    ), f'Prometheus target not found: {target} x {count}'


def assert_service_is_running_and_enabled(host, service):
    s = testinfra.get_host(f'ansible://{host}').service(service)
    assert s.exists, f'{service} is not installed on {host}'
    assert s.is_running, f'{service} is not running on {host}'
    assert s.is_enabled, f'{service} is not enabled on {host}'


def assert_service_is_stopped_and_disabled(host, service):
    s = testinfra.get_host(f'ansible://{host}').service(service)
    assert not s.is_running, f'{service} is still running on {host}'
    assert not s.is_enabled, f'{service} is still enabled on {host}'


def assert_user_exists(host, user_groups):
    user, groups_cs = user_groups.split(':')
    groups = groups_cs.split(',') if groups_cs else []
    u = testinfra.get_host(f'ansible://{host}').user(user)
    assert u.exists, f'User {user} does not exist on {host}'
    if groups:
        for group in groups:
            assert group in u.groups, f'User {user} is not a member of group {group} on {host}'


def assert_web_page_has_content(host, url, content):
    r = testinfra.get_host(f'ansible://{host}').run(f'curl -Ls {url}')
    assert content in r.stdout, f"Required content '{content}' is not found on {host} -> {url}"


def cleanup():
    shutil.rmtree('.pytest_cache', ignore_errors=True)
    shutil.rmtree('__pycache__', ignore_errors=True)


def get_hosts(group):
    out = subprocess.check_output(['ansible-inventory', '--list'])
    inventory = json.loads(out)

    if group not in inventory:
        return []

    if group == 'all':
        return inventory['_meta']['hostvars'].keys()

    if 'hosts' in inventory[group]:
        return inventory[group]['hosts']

    return []


#
# Local tests
#

def test_local_ansible_version():
    out = subprocess.check_output(['ansible', '--version'], text=True).partition('\n')[0]
    assert 'ansible [core 2.21.' in out, f'Wrong Ansible version: {out}'


@pytest.mark.parametrize('file', sorted(set(repo['files'])))
def test_local_repo_file_exists(file):
    assert os.path.exists(file), f'{file} is missing in the repository'


#
# Any server tests
#

if lab >= 5:
    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_systemd_resolved_is_stopped_and_disabled(host):
        assert_service_is_stopped_and_disabled(host, 'systemd-resolved')  # 5.6

    @pytest.mark.parametrize('host', get_hosts('all'))
    @pytest.mark.parametrize('addr', sorted(set(all_servers['addresses_resolvable'])))
    def test_host_is_resolvable(host, addr):
        h = testinfra.get_host(f'ansible://{host}')
        if addr == '__my_vms__':
            addrs = set(get_hosts('all'))
        else:
            addrs = [addr]

        for a in addrs:
            assert h.addr(a).is_resolvable, f'Cannot resolve {a} from {host}'

if lab >= 6:
    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_node_exporter_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'prometheus-node-exporter')  # 6.1

    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_node_exporter_is_listening(host):
        assert_process_is_listening(host, 'prometheus-node-exporter@tcp://0.0.0.0:9100')  # 6.1

if lab >= 8:
    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_alloy_config(host):
        assert_file_does_not_contain(host, '/etc/alloy/config.alloy:192.168.4')  # 8.2 (implicit)
        if lab >= 12:
            assert_file_does_not_contain(host, '/etc/alloy/config.alloy:uwsgi')  # 12.7

    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_alloy_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'alloy')  # 8.2

    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_alloy_is_listening(host):
        assert_process_is_listening(host, 'alloy@tcp://0.0.0.0:12345')  # 8.2

    @pytest.mark.parametrize('host', get_hosts('all'))
    @pytest.mark.parametrize('user_groups', sorted(set(all_servers['users'])))
    def test_user_exists(host, user_groups):
        assert_user_exists(host, user_groups)

if lab >= 9:
    @pytest.mark.parametrize('host', get_hosts('all'))
    @pytest.mark.parametrize('file_owner_group_mode', sorted(set(all_servers['files'])))
    def test_file_exists(host, file_owner_group_mode):
        assert_file_exists(host, file_owner_group_mode)

if lab >= 10:
    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_duplicity_is_installed(host):
        assert_file_exists(host, '/usr/bin/duplicity:root:root:755')  # 10.1

    @pytest.mark.parametrize('host', get_hosts('all'))
    def test_backup_restore_dir_exists(host):
        assert_file_exists(host, '/home/backup/restore:backup::700')  # 10.1

if lab >= 12:
    @pytest.mark.parametrize('host', sorted(set(get_hosts('grafana_servers') + get_hosts('web_servers'))))
    def test_docker_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'docker')  # 12.1, 12.6


#
# DNS server tests
#

if lab >= 5:
    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'bind9')  # 5.2

    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_is_listening(host):
        assert_process_is_listening(host, 'named@tcp://__ip__:53')  # 5.2

if lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_stats_are_exposed(host):
        assert_process_is_listening(host, 'named@tcp://127.0.0.1:8053')  # 7.2

    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_exporter_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'prometheus-bind-exporter')  # 7.2

    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_exporter_is_listening(host):
        assert_process_is_listening(host, 'prometheus-bind-exporter@tcp://0.0.0.0:9119')  # 7.2

    @pytest.mark.parametrize('host', get_hosts('dns_servers'))
    def test_bind_up_metric_is_1(host):
        assert_web_page_has_content(host, 'http://localhost:9119/metrics', 'bind_up 1')  # 7.2


#
# Prometheus server tests
#

if lab >= 6:
    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    @pytest.mark.parametrize('file_pattern', sorted(set(prometheus_servers['file_patterns_missing'])))
    def test_prometheus_server_file_does_not_contain(host, file_pattern):
        assert_file_does_not_contain(host, file_pattern)

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    @pytest.mark.parametrize('service', sorted(set(prometheus_servers['services'])))
    def test_prometheus_sevice_is_running_and_enabled(host, service):
        assert_service_is_running_and_enabled(host, service)

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    @pytest.mark.parametrize('process_socket', sorted(set(prometheus_servers['process_sockets'])))
    def test_prometheus_service_is_listening(host, process_socket):
        assert_process_is_listening(host, process_socket)

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_ready(host):
        assert_web_page_has_content(host, 'http://localhost/prometheus/metrics', 'prometheus_ready 1')  # 6.3, 6.4

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_node_exists(host):
        assert_prometheus_target_exists(host, 'node', 2 if lab < 15 else 3)  # 6.2, 6.4

if lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    @pytest.mark.parametrize('metric', sorted(set(prometheus_servers['nginx_metrics'])))
    def test_prometheus_server_nginx_metric_exposed(host, metric):
        assert_web_page_has_content(host, 'http://localhost:9113/metrics', metric)

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_bind_exists(host):
        assert_prometheus_target_exists(host, 'bind', 1 if lab < 14 else 2 if lab < 15 else 3)  # 7.2

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_mysql_exists(host):
        assert_prometheus_target_exists(host, 'mysql', 1 if lab < 11 else 2)  # 7.1

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_nginx_exists(host):
        assert_prometheus_target_exists(host, 'nginx', 2 if lab < 15 else 1)  # 7.3

if lab >= 8:
    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_alloy_exists(host):
        assert_prometheus_target_exists(host, 'alloy', 2 if lab < 15 else 3)  # 8.4

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_loki_exists(host):
        assert_prometheus_target_exists(host, 'loki')  # 8.4

if lab >= 10:
    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_backup_cron_exists(host):
        assert_file_exists(host, '/etc/cron.d/prometheus-backup:root:root:644')  # 10.6

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_backup_exists(host):
        assert_prometheus_target_exists(host, 'backup')  # 10.8

if lab >= 13:
    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_haproxy_exists(host):
        assert_prometheus_target_exists(host, 'haproxy', 2)  # 13.4

    @pytest.mark.parametrize('host', get_hosts('prometheus_servers'))
    def test_prometheus_target_keepalived_exists(host):
        assert_prometheus_target_exists(host, 'keepalived', 2)  # 13.5


#
# Loki server tests
#

if lab >= 8:
    @pytest.mark.parametrize('host', get_hosts('loki_servers'))
    def test_loki_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'loki')  # 8.1

    @pytest.mark.parametrize('host', get_hosts('loki_servers'))
    def test_loki_is_listening(host):
        assert_process_is_listening(host, 'loki@tcp://0.0.0.0:3100')  # 8.1

    @pytest.mark.parametrize('host', get_hosts('loki_servers'))
    def test_loki_html_content(host):
        assert_web_page_has_content(host, 'http://localhost:3100/ready', 'ready')  # 8.1

if lab >= 10:
    @pytest.mark.parametrize('host', get_hosts('loki_servers'))
    def test_loki_backup_dir_exists(host):
        assert_file_exists(host, '/home/backup/loki:backup::700')  # 10.1

    @pytest.mark.parametrize('host', get_hosts('loki_servers'))
    def test_loki_backup_cron_exists(host):
        assert_file_exists(host, '/etc/cron.d/loki-backup:root:root:644')  # 10.6


#
# Grafana server tests
#

if lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('grafana_servers'))
    @pytest.mark.parametrize('file_owner_group_mode', sorted(set(grafana_servers['files'])))
    def test_grafana_file_exists(host, file_owner_group_mode):
        assert_file_exists(host, file_owner_group_mode)

if 11 >= lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('grafana_servers'))
    def test_grafana_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'grafana-server')  # 7.4

    @pytest.mark.parametrize('host', get_hosts('grafana_servers'))
    def test_grafana_is_listening(host):
        # Need to use 127.0.0.1 in the Grafana configuration to bind to local interface
        assert_process_is_listening(host, 'grafana-server@tcp://0.0.0.0:3000')  # 7.4

if lab >= 12:
    @pytest.mark.parametrize('host', get_hosts('grafana_servers'))
    def test_grafana_container_is_listening(host):
        assert_file_does_not_exist(host, '/etc/grafana')  # 12.2
        # Need to use 127.0.0.1 in the Docker container configuration to bind to local interface
        assert_process_is_listening(host, 'docker-proxy@tcp://0.0.0.0:3001')  # 12.5

if lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('grafana_servers'))
    def test_grafana_html_content(host):
        assert_web_page_has_content(host, 'http://localhost/grafana', '<title>Grafana')  # 7.5


#
# Database server tests
#

if lab >= 4:
    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    @pytest.mark.parametrize('file_owner_group_mode', sorted(set(db_servers['files'])))
    def test_db_server_file_exists(host, file_owner_group_mode):
        assert_file_exists(host, file_owner_group_mode)

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    @pytest.mark.parametrize('service', sorted(set(db_servers['services'])))
    def test_db_service_is_running_and_enabled(host, service):
        assert_service_is_running_and_enabled(host, service)

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    @pytest.mark.parametrize('process_socket', sorted(set(db_servers['process_sockets'])))
    def test_db_service_is_listening(host, process_socket):
        assert_process_is_listening(host, process_socket)

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_database_agama_exists(host):
        h = testinfra.get_host(f'ansible://{host}')
        o = h.run("sudo mysql -Nse 'SHOW DATABASES'").stdout
        assert 'agama' in o, f'MySQL database agama is missing on {host}'  # 4.6

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_user_agama_exists(host):
        assert_mysql_user_exists(host, 'agama@%', 'ALL PRIVILEGES ON `agama`.*')  # 4.7

if lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_user_exporter_exists(host):
        assert_mysql_user_exists(host, 'exporter@localhost', 'SELECT, PROCESS, REPLICATION CLIENT ON *.*')  # 7.1
        assert_mysql_user_missing(host, 'exporter@%')

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    @pytest.mark.parametrize('metric', sorted(set(db_servers['mysql_metrics'])))
    def test_mysql_metric_exposed(host, metric):
        assert_web_page_has_content(host, 'http://localhost:9104/metrics', metric)

if lab >= 10:
    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_db_server_backup_dir_exists(host):
        assert_file_exists(host, '/home/backup/mysql:backup::700')  # 10.1

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_user_backup_exists(host):
        assert_mysql_user_exists(host, 'backup@localhost', 'SELECT, LOCK TABLES ON `agama`.*')  # 10.2
        assert_mysql_user_missing(host, 'backup@%')

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_user_backup_config_exists(host):
        assert_file_exists(host, '/home/backup/.my.cnf:backup::400')  # 10.2

    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_backup_cron_exists(host):
        assert_file_exists(host, '/etc/cron.d/mysql-backup:root:root:644')  # 10.3

if lab >= 11:
    @pytest.mark.parametrize('host', get_hosts('db_servers'))
    def test_mysql_user_replication_exists(host):
        assert_mysql_user_exists(host, 'replication@%', 'REPLICATION SLAVE ON *.*')  # 11.2


#
# Web server tests (labs 2+)
#

if lab >= 2:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    @pytest.mark.parametrize('file_owner_group_mode', sorted(set(web_servers['files'])))
    def test_web_server_file_exists(host, file_owner_group_mode):
        assert_file_exists(host, file_owner_group_mode)

if 12 >= lab >= 2:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'nginx')  # 2.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_is_listening(host):
        assert_process_is_listening(host, 'nginx@tcp://0.0.0.0:80')  # 2.4

if 11 >= lab >= 3:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_uwsgi_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'uwsgi')  # 3.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_uwsgi_is_listening(host):
        assert_process_is_listening(host, 'uwsgi@tcp://127.0.0.1:5000')  # 3.3

if 12 >= lab >= 2:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    @pytest.mark.parametrize('content', sorted(set(web_servers['html_patterns'])))
    def test_web_server_html_content(host, content):
        assert_web_page_has_content(host, 'http://localhost', content)

if 11 >= lab >= 5:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    @pytest.mark.parametrize('file_pattern', sorted(set(web_servers['file_patterns_missing'])))
    def test_web_server_file_does_not_contain(host, file_pattern):
        assert_file_does_not_contain(host, file_pattern)

if 12 >= lab >= 7:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_status_is_exposed(host):
        assert_process_is_listening(host, 'nginx@tcp://127.0.0.1:8080')  # 7.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_exporter_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'prometheus-nginx-exporter')  # 7.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_exporter_is_listening(host):
        assert_process_is_listening(host, 'prometheus-nginx-exporter@tcp://0.0.0.0:9113')  # 7.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_nginx_up_metric_is_1(host):
        assert_web_page_has_content(host, 'http://localhost:9113/metrics', 'nginx_up 1')  # 7.3

if lab >= 12:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_agama_container_is_listening(host):
        assert_file_does_not_exist(host, '/etc/uwsgi')  # 12.6
        # Need to use 127.0.0.1 in the Docker container configuration to bind to local interface
        assert_process_is_listening(host, 'docker-proxy@tcp://0.0.0.0:8001')  # 12.6
        if lab >= 13:
            assert_process_is_listening(host, 'docker-proxy@tcp://0.0.0.0:8002')  # 13.1

if lab >= 13:
    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_config(host):
        assert_file_does_not_contain(host, '/etc/haproxy/haproxy.cfg:127.0.0.')  # 13.3
        assert_file_does_not_contain(host, '/etc/haproxy/haproxy.cfg:192.168.')  # 13.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'haproxy')  # 13.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_is_listening(host):
        assert_process_is_listening(host, 'haproxy@tcp://0.0.0.0:88')  # 13.3

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_stats_are_exposed(host):
        assert_process_is_listening(host, 'haproxy@tcp://127.0.0.1:8088')  # 13.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_exporter_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'prometheus-haproxy-exporter')  # 13.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_exporter_is_listening(host):
        assert_process_is_listening(host, 'prometheus-haproxy-exporter@tcp://0.0.0.0:9101')  # 13.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_haproxy_up_metric_is_1(host):
        assert_web_page_has_content(host, 'http://localhost:9101/metrics', 'haproxy_up 1')  # 13.4

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_keepalived_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'keepalived')  # 13.2

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_keepalived_exporter_is_running_and_enabled(host):
        assert_service_is_running_and_enabled(host, 'prometheus-keepalived-exporter')  # 13.5

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_keepalived_exporter_is_listening(host):
        assert_process_is_listening(host, 'prometheus-keepalived-exporter@tcp://0.0.0.0:9165')  # 13.5

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    def test_keepalived_up_metric_is_1(host):
        assert_web_page_has_content(host, 'http://localhost:9165/metrics', 'keepalived_up 1')  # 13.5

    @pytest.mark.parametrize('host', get_hosts('web_servers'))
    @pytest.mark.parametrize('content', sorted(set(web_servers['html_patterns'])))
    def test_web_server_html_content(host, content):
        assert_web_page_has_content(host, 'http://localhost:88', content)


#
# Main
#

atexit.register(cleanup)
