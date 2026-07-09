import socket
import os
import mimetypes
from template import Template


def tcp_server():
    # Menggunakan 0.0.0.0 agar bisa diakses dari perangkat lain di jaringan yang sama (bukan hanya localhost)
    SERVER_HOST = '0.0.0.0'
    SERVER_PORT = 8020

    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_socket.bind((SERVER_HOST, SERVER_PORT))
    server_socket.listen()

    print(f'Server berjalan di port {SERVER_PORT}...')
    print('Akses dari komputer ini: http://localhost:8020')
    print('Akses dari perangkat lain (gunakan IP address komputer ini): http://<IP-ADDRESS>:8020')

    while True:
        try:
            client_connection, client_address = server_socket.accept()
            request = client_connection.recv(1024).decode()
            print('Request dari %s : %s' % (client_address[0], request.split("\n")[0] if request else "Empty"))

            if request and request.strip():
                response = handle_request(request)
                client_connection.sendall(response)

            client_connection.close()
        except KeyboardInterrupt:
            print("\nMematikan server...")
            break
        except Exception as e:
            print(f"Error handling request: {e}")
            if 'client_connection' in locals() and client_connection.fileno() != -1:
                client_connection.close()

    server_socket.close()


def handle_request(request):
    request_message = str(request).split("\r\n")
    request_line = request_message[0]

    words = request_line.split()

    if len(words) < 3:
        return b"HTTP/1.1 400 Bad Request\r\n\r\nBad Request"

    method = words[0]
    uri = words[1].strip("/")
    if '?' in uri:
        uri = uri.split('?')[0]
    http_version = words[2]

    if uri == '':
        uri = 'index.html'

    if method == 'GET':
        response = handle_get(uri, http_version)
    elif method == "POST":
        data = request_message[len(request_message) - 1]
        response = handle_post(uri, http_version, data)
    else:
        response = b"HTTP/1.1 405 Method Not Allowed\r\n\r\nMethod Not Allowed"

    return response


def handle_get(uri, http_version):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    uri = os.path.join(base_dir, "htdocs", uri)

    if os.path.exists(uri) and not os.path.isdir(uri):
        response_line = b' '.join([http_version.encode(), b'200', b'OK'])

        content_type = mimetypes.guess_type(uri)[0] or 'text/html'
        entity_header = b''.join([b'Content-Type: ', content_type.encode()])

        with open(uri, 'rb') as file:
            message_body = file.read()
    else:
        response_line = b' '.join([http_version.encode(), b'404', b'Not Found'])
        entity_header = b'Content-Type: text/html'
        message_body = b'<h1>404 Not Found - Sistem Tidak Menemukan Halaman</h1>'

    crlf = b'\r\n'
    response = b''.join([response_line, crlf, entity_header, crlf, crlf, message_body])

    return response


def handle_post(uri, http_version, data):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    uri = os.path.join(base_dir, "htdocs", uri)

    if os.path.exists(uri) and not os.path.isdir(uri):
        response_line = b' '.join([http_version.encode(), b'200', b'OK'])

        content_type = mimetypes.guess_type(uri)[0] or 'text/html'
        entity_header = b''.join([b'Content-Type: ', content_type.encode()])

        with open(uri, 'r', encoding='utf-8') as file:
            html = file.read()

        _POST = {}

        if data:
            for i in data.split("&"):
                if "=" in i:
                    x = i.split("=")
                    # Simple unquote for URL encoded data (replaces + with space for simplicity)
                    _POST[x[0]] = x[1].replace('+', ' ')

        context = {
            '_POST': _POST
        }

        t = Template(html)
        try:
            message_body = t.render(context).encode('utf-8')
        except Exception as e:
            message_body = f"Template error: {e}".encode('utf-8')
    else:
        response_line = b' '.join([http_version.encode(), b'404', b'Not Found'])
        entity_header = b'Content-Type: text/html'
        message_body = b'<h1>404 Not Found</h1>'

    crlf = b'\r\n'
    response = b''.join([response_line, crlf, entity_header, crlf, crlf, message_body])

    return response


if __name__ == "__main__":
    tcp_server()
