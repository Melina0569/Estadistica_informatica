const frontendPathIndex = window.location.pathname.search(/\/frontend(?:\/|$)/);
const appBasePath = frontendPathIndex >= 0
    ? `${window.location.pathname.slice(0, frontendPathIndex)}/`
    : window.location.pathname.startsWith("/dataunmsm")
        ? "/dataunmsm/"
        : "/";

window.DATAUNMSM_BASE_PATH = appBasePath.slice(0, -1);
