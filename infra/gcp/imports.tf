# Everything below already exists. These blocks adopt it into the state, so the
# first apply changes nothing it does not have to. Remove this file after the
# first successful apply (importing twice is harmless, but the blocks are then dead).

import {
  to = google_service_account.api
  id = "projects/multicloud-finops/serviceAccounts/sa-finops-api@multicloud-finops.iam.gserviceaccount.com"
}
import {
  to = google_service_account.transfer
  id = "projects/multicloud-finops/serviceAccounts/sa-finops-transfer@multicloud-finops.iam.gserviceaccount.com"
}
import {
  to = google_service_account.deploy
  id = "projects/multicloud-finops/serviceAccounts/sa-finops-ci@multicloud-finops.iam.gserviceaccount.com"
}
import {
  to = google_storage_bucket.raw
  id = "multicloud-finops/multihub-finops-raw-831198532708"
}
import {
  to = google_bigquery_dataset.finops
  id = "projects/multicloud-finops/datasets/multihub_finops"
}
import {
  to = google_artifact_registry_repository.images
  id = "projects/multicloud-finops/locations/asia-south1/repositories/multihub-finops"
}
import {
  to = google_compute_global_address.ip
  id = "projects/multicloud-finops/global/addresses/finops-ip"
}
import {
  to = google_compute_region_network_endpoint_group.neg
  id = "projects/multicloud-finops/regions/asia-south1/networkEndpointGroups/finops-neg"
}
import {
  to = google_compute_backend_service.backend
  id = "projects/multicloud-finops/global/backendServices/finops-backend"
}
import {
  to = google_compute_url_map.map
  id = "projects/multicloud-finops/global/urlMaps/finops-map"
}
import {
  to = google_compute_managed_ssl_certificate.cert
  id = "projects/multicloud-finops/global/sslCertificates/finops-cert"
}
import {
  to = google_compute_target_https_proxy.proxy
  id = "projects/multicloud-finops/global/targetHttpsProxies/finops-proxy"
}
import {
  to = google_compute_global_forwarding_rule.https
  id = "projects/multicloud-finops/global/forwardingRules/finops-fr"
}
