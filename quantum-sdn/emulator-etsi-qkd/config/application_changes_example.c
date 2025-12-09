
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <sysrepo.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>

#define MAX_STRING 256
#define PORT 5055

static const char* ev_to_str(sr_event_t ev) {
    switch (ev) {
        case SR_EV_UPDATE: return "update";
        case SR_EV_CHANGE: return "change";
        case SR_EV_DONE: return "done";
        case SR_EV_ABORT: return "abort";
        default: return "unknown";
    }
}

void stringify_value(sr_val_t *val, char *buf, size_t buf_len) {
    if (!val || !buf) return;
    switch (val->type) {
        case SR_STRING_T:
        case SR_IDENTITYREF_T:
        case SR_ENUM_T:
        case SR_INSTANCEID_T:
        case SR_ANYXML_T:
        case SR_ANYDATA_T:
            snprintf(buf, buf_len, "%s", val->data.string_val);
            break;
        case SR_BOOL_T:
            snprintf(buf, buf_len, "%s", val->data.bool_val ? "true" : "false");
            break;
        case SR_UINT8_T:
            snprintf(buf, buf_len, "%u", val->data.uint8_val);
            break;
        case SR_UINT16_T:
            snprintf(buf, buf_len, "%u", val->data.uint16_val);
            break;
        case SR_UINT32_T:
            snprintf(buf, buf_len, "%u", val->data.uint32_val);
            break;
        case SR_UINT64_T:
            snprintf(buf, buf_len, "%lu", val->data.uint64_val);
            break;
        case SR_INT8_T:
            snprintf(buf, buf_len, "%d", val->data.int8_val);
            break;
        case SR_INT16_T:
            snprintf(buf, buf_len, "%d", val->data.int16_val);
            break;
        case SR_INT32_T:
            snprintf(buf, buf_len, "%d", val->data.int32_val);
            break;
        case SR_INT64_T:
            snprintf(buf, buf_len, "%ld", val->data.int64_val);
            break;
        case SR_DECIMAL64_T:
            snprintf(buf, buf_len, "%f", val->data.decimal64_val);
            break;
        default:
            snprintf(buf, buf_len, "<unknown type>");
            break;
    }
}

void send_request(sr_val_t *old_value, sr_val_t *new_value, int type) {
    int sockfd;
    struct sockaddr_in servaddr;
    char o_value[MAX_STRING] = "";
    char n_value[MAX_STRING] = "";
    const char *xpath = NULL;

    if (type == 0) {
        if (!old_value || !new_value || !new_value->xpath) {
            printf("⚠️ Skipped: Invalid values for modify.\n");
            return;
        }
        xpath = new_value->xpath;
        stringify_value(old_value, o_value, MAX_STRING);
        stringify_value(new_value, n_value, MAX_STRING);
    } else if (type == 1) {
        if (!new_value || !new_value->xpath) {
            printf("⚠️ Skipped: Invalid values for create.\n");
            return;
        }
        xpath = new_value->xpath;
        strncpy(o_value, "creation", MAX_STRING - 1);
        strncpy(n_value, "new_link", MAX_STRING - 1);
    } else if (type == 2) {
        if (!old_value || !old_value->xpath) {
            printf("⚠️ Skipped: Invalid values for delete.\n");
            return;
        }
        xpath = old_value->xpath;
        stringify_value(old_value, o_value, MAX_STRING);
        strncpy(n_value, "deleted", MAX_STRING - 1);
    } else {
        printf("⚠️ Skipped: Unknown type.\n");
        return;
    }

    char string_to_send[1024];
    snprintf(string_to_send, sizeof(string_to_send),
        "{ \"parameter_name\": \"%s\", \"old_value\": \"%s\", \"new_value\": \"%s\" }",
        xpath, o_value, n_value);

    printf("📤 Sending to Python Server:\n%s\n", string_to_send);

    sockfd = socket(AF_INET, SOCK_STREAM, 0);
    if (sockfd < 0) {
        perror("❌ Socket creation failed");
        return;
    }

    memset(&servaddr, 0, sizeof(servaddr));
    servaddr.sin_family = AF_INET;
    servaddr.sin_addr.s_addr = inet_addr("127.0.0.1");
    servaddr.sin_port = htons(PORT);

    if (connect(sockfd, (struct sockaddr *)&servaddr, sizeof(servaddr)) < 0) {
        perror("❌ Connection to server failed");
        close(sockfd);
        return;
    }

    if (send(sockfd, string_to_send, strlen(string_to_send), 0) < 0) {
        perror("❌ Sending failed");
    } else {
        printf("✅ Message sent successfully.\n");
    }
    close(sockfd);
}

bool is_target_leaf(const char *xpath);

bool is_target_leaf(const char *xpath) {
    const char *leaf = strrchr(xpath, '/');
    if (!leaf || !*(leaf + 1)) return false;
    leaf++;  // move past the '/'

    return
        strcmp(leaf, "qkdl_id") == 0; //||                	// Link ID
        //strcmp(leaf, "qkdl_status") == 0 ||            	// Link status
        // strcmp(leaf, "expected_consumption") == 0 || // Performance
        // strcmp(leaf, "skr") == 0 ||                  // Performance
        // strcmp(leaf, "eskr") == 0 ||                 // Performance
        // strcmp(leaf, "perf_type") == 0 ||            // Performance
        // strcmp(leaf, "value") == 0 ||                // Performance
        // strcmp(leaf, "virt_prev_hop") == 0 ||        // Virtual link
        // strcmp(leaf, "virt_bandwidth") == 0 ||       // Virtual bandwidth
        // strcmp(leaf, "phys_channel_att") == 0 ||     // Physical attenuation
        // strcmp(leaf, "phys_wavelength") == 0 ||      // Wavelength
        // strcmp(leaf, "phys_qkd_role") == 0 ||        // Transmitter/Receiver
        // strcmp(leaf, "qkdl_auth_sign") == 0 ||       // Signature
        //strcmp(leaf, "qkdl_auth_status") == 0 ||      // Auth status
        //strcmp(leaf, "qkdl_enable") == 0 ||	   	// Enable flag
        // strcmp(leaf, "qkdn_id") == 0 ||              // Node ID
        // strcmp(leaf, "qkdi_id") == 0 ||              // Interface ID
        // strcmp(leaf, "qkdl_type") == 0 ||            // Link type
        // strcmp(leaf, "message") == 0 ||              // Message (alarm/event)
        // strcmp(leaf, "severity") == 0 ||             // Severity (alarm/event)
        // strcmp(leaf, "reason") == 0;                 // Reason (notification)
}

static int module_change_cb(sr_session_ctx_t *session, uint32_t sub_id, const char *module_name, const char *xpath,
                             sr_event_t event, uint32_t request_id, void *private_data) {
    sr_change_iter_t *it = NULL;
    int rc = SR_ERR_OK;
    char path[512];
    sr_change_oper_t oper;
    sr_val_t *old_value = NULL;
    sr_val_t *new_value = NULL;

    printf("\n\n========== EVENT %s CHANGES: ==========\n\n", ev_to_str(event));

    if (xpath) {
        snprintf(path, sizeof(path), "%s//.", xpath);
    } else {
        snprintf(path, sizeof(path), "/%s:*//.", module_name);
    }

    rc = sr_get_changes_iter(session, path, &it);
    if (rc != SR_ERR_OK) {
        goto cleanup;
    }

while ((rc = sr_get_change_next(session, it, &oper, &old_value, &new_value)) == SR_ERR_OK) {
    // 🔍 Debug print to verify what xpath is being checked and if it matches
    const char *current_xpath = new_value ? new_value->xpath : (old_value ? old_value->xpath : "NULL");
    printf(">>> Change xpath: %s | Matched: %s\n", current_xpath,
           is_target_leaf(current_xpath) ? "YES" : "NO");

    if (event != SR_EV_DONE) {
        sr_free_val(old_value);
        sr_free_val(new_value);
        continue;
    }

    switch (oper) {
        case SR_OP_CREATED:
            if (is_target_leaf(new_value ? new_value->xpath : NULL))
                send_request(NULL, new_value, 1);
            break;
        case SR_OP_MODIFIED:
            if (is_target_leaf(new_value ? new_value->xpath : NULL))
                send_request(old_value, new_value, 0);
            break;
        case SR_OP_DELETED:
            if (is_target_leaf(old_value ? old_value->xpath : NULL))
                send_request(old_value, NULL, 2);
            break;
        default:
            break;
    }

    sr_free_val(old_value);
    sr_free_val(new_value);
}

  

cleanup:
    sr_free_change_iter(it);
    return SR_ERR_OK;
}




int main() {
    sr_conn_ctx_t *conn = NULL;
    sr_session_ctx_t *sess = NULL;
    sr_subscription_ctx_t *sub = NULL;
    const char *module_name = "etsi-qkd-sdn-node";

    sr_connect(SR_CONN_DEFAULT, &conn);
    sr_session_start(conn, SR_DS_RUNNING, &sess);
    sr_module_change_subscribe(sess, module_name, NULL, module_change_cb, NULL, 0, SR_SUBSCR_DEFAULT, &sub);

    printf("👂 Listening for changes on module: %s\n", module_name);
    while (1) sleep(1000);

    sr_disconnect(conn);
    return 0;
}


