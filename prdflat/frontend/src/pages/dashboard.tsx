/**
 * Main Dashboard Page for FlatFinder
 */

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/router';
import { toast } from 'react-hot-toast';
import {
  HomeIcon,
  HeartIcon,
  EnvelopeIcon,
  ChartBarIcon,
  Cog6ToothIcon,
  MagnifyingGlassIcon,
  MapPinIcon,
  CurrencyDollarIcon,
} from '@heroicons/react/24/outline';
import { HeartIcon as HeartSolid } from '@heroicons/react/24/solid';

import apiClient from '../lib/api';

interface Listing {
  id: string;
  title: string;
  price: number;
  bedrooms?: number;
  bathrooms?: number;
  address?: string;
  neighborhood?: string;
  city: string;
  images: string[];
  gem_score: number;
  created_at: string;
}

interface Match {
  id: string;
  match_score: number;
  user_status: string;
  listing: Listing;
  created_at: string;
}

interface UserProfile {
  target_city: string;
  desired_bedrooms?: number;
  budget_min?: number;
  budget_max?: number;
  neighborhoods: string[];
  must_haves: string[];
  vibe_check_keywords: string[];
}

const Dashboard: React.FC = () => {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState('matches');
  const [matches, setMatches] = useState<Match[]>([]);
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      
      // Load user profile
      const profileData = await apiClient.getProfile();
      setProfile(profileData);
      
      // Load matches
      const matchesData = await apiClient.getMatches();
      setMatches(matchesData);
      
      // Load stats
      const statsData = await apiClient.getMatchStats();
      setStats(statsData);
      
    } catch (error) {
      console.error('Error loading dashboard:', error);
      toast.error('Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  const handleMatchAction = async (matchId: string, action: string) => {
    try {
      await apiClient.updateMatchStatus(matchId, action);
      
      // Update local state
      setMatches(matches.map(match => 
        match.id === matchId ? { ...match, user_status: action } : match
      ));
      
      toast.success(`Listing marked as ${action}`);
    } catch (error) {
      console.error('Error updating match:', error);
      toast.error('Failed to update listing status');
    }
  };

  const handleSendOutreach = async (listingId: string) => {
    try {
      await apiClient.sendOutreach(listingId);
      
      // Update match status to contacted
      setMatches(matches.map(match => 
        match.listing.id === listingId ? { ...match, user_status: 'contacted' } : match
      ));
      
      toast.success('Outreach email sent successfully!');
    } catch (error: any) {
      console.error('Error sending outreach:', error);
      const errorMessage = error.response?.data?.detail || 'Failed to send outreach email';
      toast.error(errorMessage);
    }
  };

  const refreshMatches = async () => {
    try {
      await apiClient.refreshMatches();
      toast.success('Finding new matches...');
      
      // Reload matches after a brief delay
      setTimeout(() => {
        loadDashboardData();
      }, 2000);
    } catch (error) {
      console.error('Error refreshing matches:', error);
      toast.error('Failed to refresh matches');
    }
  };

  const formatPrice = (price: number) => {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency: 'USD',
      minimumFractionDigits: 0,
    }).format(price);
  };

  const getGemScoreColor = (score: number) => {
    if (score >= 0.8) return 'text-green-600 bg-green-100';
    if (score >= 0.6) return 'text-yellow-600 bg-yellow-100';
    return 'text-gray-600 bg-gray-100';
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'interested': return 'text-green-600 bg-green-100';
      case 'contacted': return 'text-blue-600 bg-blue-100';
      case 'not_interested': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading your dashboard...</p>
        </div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <HomeIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Welcome to FlatFinder!</h2>
          <p className="text-gray-600 mb-4">First, let's set up your dream apartment profile.</p>
          <button
            onClick={() => router.push('/profile')}
            className="bg-blue-600 text-white px-6 py-2 rounded-lg hover:bg-blue-700"
          >
            Create Profile
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <HomeIcon className="h-8 w-8 text-blue-600" />
              <h1 className="ml-2 text-xl font-bold text-gray-900">FlatFinder</h1>
            </div>
            
            <div className="flex items-center space-x-4">
              <button
                onClick={() => router.push('/profile')}
                className="text-gray-600 hover:text-gray-900"
              >
                <Cog6ToothIcon className="h-6 w-6" />
              </button>
              <button
                onClick={() => {
                  apiClient.logout();
                  router.push('/login');
                }}
                className="text-red-600 hover:text-red-700 font-medium"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Overview */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="bg-white p-6 rounded-lg shadow-sm">
              <div className="flex items-center">
                <MagnifyingGlassIcon className="h-8 w-8 text-blue-600" />
                <div className="ml-4">
                  <p className="text-sm text-gray-600">Total Matches</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_matches}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-lg shadow-sm">
              <div className="flex items-center">
                <HeartIcon className="h-8 w-8 text-green-600" />
                <div className="ml-4">
                  <p className="text-sm text-gray-600">Interested</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.interested_matches}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-lg shadow-sm">
              <div className="flex items-center">
                <EnvelopeIcon className="h-8 w-8 text-purple-600" />
                <div className="ml-4">
                  <p className="text-sm text-gray-600">Contacted</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.contacted_matches}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white p-6 rounded-lg shadow-sm">
              <div className="flex items-center">
                <ChartBarIcon className="h-8 w-8 text-indigo-600" />
                <div className="ml-4">
                  <p className="text-sm text-gray-600">Match Rate</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.match_rate}%</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Main Content */}
        <div className="bg-white rounded-lg shadow-sm">
          {/* Tab Navigation */}
          <div className="border-b border-gray-200">
            <div className="flex space-x-8 px-6">
              <button
                onClick={() => setActiveTab('matches')}
                className={`py-4 px-1 border-b-2 font-medium text-sm ${
                  activeTab === 'matches'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700'
                }`}
              >
                Your Matches ({matches.length})
              </button>
            </div>
          </div>

          {/* Tab Content */}
          <div className="p-6">
            {activeTab === 'matches' && (
              <div>
                <div className="flex justify-between items-center mb-6">
                  <h2 className="text-lg font-semibold text-gray-900">
                    Apartment Matches for {profile.target_city}
                  </h2>
                  <button
                    onClick={refreshMatches}
                    className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 flex items-center"
                  >
                    <MagnifyingGlassIcon className="h-4 w-4 mr-2" />
                    Find New Matches
                  </button>
                </div>

                {matches.length === 0 ? (
                  <div className="text-center py-12">
                    <HomeIcon className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                    <h3 className="text-lg font-medium text-gray-900 mb-2">No matches yet</h3>
                    <p className="text-gray-600 mb-4">
                      Click "Find New Matches" to discover apartments that fit your criteria.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-6">
                    {matches.map((match) => (
                      <div key={match.id} className="border border-gray-200 rounded-lg p-6">
                        <div className="flex justify-between items-start mb-4">
                          <div className="flex-1">
                            <h3 className="text-lg font-semibold text-gray-900 mb-2">
                              {match.listing.title}
                            </h3>
                            
                            <div className="flex items-center space-x-4 text-sm text-gray-600 mb-3">
                              <span className="flex items-center">
                                <CurrencyDollarIcon className="h-4 w-4 mr-1" />
                                {formatPrice(match.listing.price)}/month
                              </span>
                              
                              {match.listing.bedrooms && (
                                <span>{match.listing.bedrooms} bed</span>
                              )}
                              
                              {match.listing.bathrooms && (
                                <span>{match.listing.bathrooms} bath</span>
                              )}
                              
                              {match.listing.address && (
                                <span className="flex items-center">
                                  <MapPinIcon className="h-4 w-4 mr-1" />
                                  {match.listing.neighborhood || match.listing.city}
                                </span>
                              )}
                            </div>
                            
                            <div className="flex items-center space-x-3">
                              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getGemScoreColor(match.match_score)}`}>
                                Gem Score: {(match.match_score * 100).toFixed(0)}%
                              </span>
                              
                              <span className={`px-2 py-1 rounded-full text-xs font-medium ${getStatusColor(match.user_status)}`}>
                                {match.user_status.replace('_', ' ')}
                              </span>
                            </div>
                          </div>
                          
                          {match.listing.images.length > 0 && (
                            <img
                              src={match.listing.images[0]}
                              alt={match.listing.title}
                              className="w-24 h-24 object-cover rounded-lg ml-4"
                            />
                          )}
                        </div>
                        
                        {/* Action buttons */}
                        <div className="flex space-x-3">
                          {match.user_status === 'new' && (
                            <>
                              <button
                                onClick={() => handleMatchAction(match.id, 'interested')}
                                className="flex items-center px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
                              >
                                <HeartSolid className="h-4 w-4 mr-2" />
                                Interested
                              </button>
                              
                              <button
                                onClick={() => handleMatchAction(match.id, 'not_interested')}
                                className="px-4 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
                              >
                                Not Interested
                              </button>
                            </>
                          )}
                          
                          {match.user_status === 'interested' && (
                            <button
                              onClick={() => handleSendOutreach(match.listing.id)}
                              className="flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                            >
                              <EnvelopeIcon className="h-4 w-4 mr-2" />
                              Contact Landlord
                            </button>
                          )}
                          
                          {match.user_status === 'contacted' && (
                            <span className="px-4 py-2 bg-blue-100 text-blue-800 rounded-lg">
                              ✓ Contacted
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;