/**
 * API client for FlatFinder backend
 */

import axios, { AxiosInstance, AxiosResponse } from 'axios';
import Cookies from 'js-cookie';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class APIClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    // Request interceptor to add auth token
    this.client.interceptors.request.use((config) => {
      const token = Cookies.get('access_token');
      if (token) {
        config.headers.Authorization = `Bearer ${token}`;
      }
      return config;
    });

    // Response interceptor for error handling
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          // Clear token and redirect to login
          Cookies.remove('access_token');
          window.location.href = '/login';
        }
        return Promise.reject(error);
      }
    );
  }

  // Auth endpoints
  async login(email: string, password: string) {
    const response = await this.client.post('/auth/login', { email, password });
    if (response.data.access_token) {
      Cookies.set('access_token', response.data.access_token, { expires: 30 });
    }
    return response.data;
  }

  async register(email: string, password: string) {
    const response = await this.client.post('/auth/register', { email, password });
    return response.data;
  }

  async logout() {
    Cookies.remove('access_token');
  }

  // Profile endpoints
  async getProfile() {
    const response = await this.client.get('/profiles/');
    return response.data;
  }

  async createProfile(profileData: any) {
    const response = await this.client.post('/profiles/', profileData);
    return response.data;
  }

  async updateProfile(profileData: any) {
    const response = await this.client.put('/profiles/', profileData);
    return response.data;
  }

  // Listings endpoints
  async getListings(params: {
    city?: string;
    neighborhood?: string;
    min_price?: number;
    max_price?: number;
    bedrooms?: number;
    exclude_scams?: boolean;
    limit?: number;
    offset?: number;
  } = {}) {
    const response = await this.client.get('/listings/', { params });
    return response.data;
  }

  async getListing(listingId: string) {
    const response = await this.client.get(`/listings/${listingId}`);
    return response.data;
  }

  // Matches endpoints
  async getMatches(status?: string, limit: number = 50) {
    const params = { limit, ...(status && { status }) };
    const response = await this.client.get('/matches/', { params });
    return response.data;
  }

  async refreshMatches(limit: number = 50) {
    const response = await this.client.post('/matches/refresh', null, {
      params: { limit }
    });
    return response.data;
  }

  async updateMatchStatus(matchId: string, status: string, notes?: string) {
    const response = await this.client.put(`/matches/${matchId}`, {
      user_status: status,
      ...(notes && { notes })
    });
    return response.data;
  }

  async getMatchStats() {
    const response = await this.client.get('/matches/stats');
    return response.data;
  }

  // Outreach endpoints
  async sendOutreach(listingId: string, personalizedMessage?: string) {
    const response = await this.client.post('/outreach/send', {
      listing_id: listingId,
      ...(personalizedMessage && { personalized_message: personalizedMessage })
    });
    return response.data;
  }

  async bulkSendOutreach(listingIds: string[], personalizedMessage?: string) {
    const response = await this.client.post('/outreach/bulk-send', {
      listing_ids: listingIds,
      ...(personalizedMessage && { personalized_message: personalizedMessage })
    });
    return response.data;
  }

  async getOutreachHistory(limit: number = 50) {
    const response = await this.client.get('/outreach/history', {
      params: { limit }
    });
    return response.data;
  }

  async getOutreachStats() {
    const response = await this.client.get('/outreach/stats');
    return response.data;
  }

  async getRateLimits() {
    const response = await this.client.get('/outreach/rate-limits');
    return response.data;
  }
}

export const apiClient = new APIClient();
export default apiClient;