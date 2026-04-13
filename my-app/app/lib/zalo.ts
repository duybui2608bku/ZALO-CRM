import { Zalo } from 'zca-js';

type GlobalZaloStore = {
  client: any | null;
  isAuthenticated: boolean;
};

const globalForZalo = global as unknown as { zcaStore: GlobalZaloStore };

export const zcaStore = globalForZalo.zcaStore || { client: null, isAuthenticated: false };

if (process.env.NODE_ENV !== 'production') {
  globalForZalo.zcaStore = zcaStore;
}

export const getZaloClient = () => zcaStore.client;
export const isUserAuthenticated = () => {
  // Ensure that if it claims to be authenticated, the client is actually the API instance, not the Zalo instance
  if (zcaStore.isAuthenticated && zcaStore.client && !zcaStore.client.listener) {
     zcaStore.isAuthenticated = false;
     zcaStore.client = null;
     return false;
  }
  return zcaStore.isAuthenticated;
};

export const setZaloClient = (client: any, authenticated: boolean = false) => { 
  zcaStore.client = client; 
  zcaStore.isAuthenticated = authenticated;
};
