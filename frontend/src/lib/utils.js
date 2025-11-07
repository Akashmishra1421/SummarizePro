import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/**
 * Utility function to merge Tailwind CSS classes with clsx
 * Combines clsx for conditional classes and tailwind-merge to handle conflicts
 */
export function cn(...inputs) {
  return twMerge(clsx(inputs));
}

/**
 * Format file size in bytes to human-readable format
 */
export function formatFileSize(bytes) {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Get file extension from filename
 */
export function getFileExtension(filename) {
  return filename.slice((filename.lastIndexOf(".") - 1 >>> 0) + 2).toLowerCase();
}

/**
 * Check if file type is valid
 */
export function isValidFileType(file, allowedTypes) {
  const extension = getFileExtension(file.name);
  return allowedTypes.includes(extension);
}

/**
 * Validate YouTube URL
 */
export function isYouTubeUrl(url) {
  const youtubeRegex = /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/;
  return youtubeRegex.test(url);
}

/**
 * Validate general URL
 */
export function isValidUrl(url) {
  try {
    new URL(url);
    return true;
  } catch {
    return false;
  }
}

/**
 * Format reading time from word count
 */
export function formatReadingTime(wordCount) {
  const wordsPerMinute = 200;
  const minutes = Math.ceil(wordCount / wordsPerMinute);
  return minutes === 1 ? '1 minute' : `${minutes} minutes`;
}

/**
 * Get sentiment color based on sentiment value
 */
export function getSentimentColor(sentiment) {
  if (!sentiment) return 'text-gray-500';
  const score = sentiment.score || 0;
  if (score > 0.3) return 'text-green-500';
  if (score < -0.3) return 'text-red-500';
  return 'text-yellow-500';
}

/**
 * Get sentiment icon based on sentiment value
 */
export function getSentimentIcon(sentiment) {
  if (!sentiment) return '😐';
  const score = sentiment.score || 0;
  if (score > 0.5) return '😄';
  if (score > 0.3) return '🙂';
  if (score < -0.5) return '😢';
  if (score < -0.3) return '😟';
  return '😐';
}

/**
 * Download blob as file
 */
export function downloadBlob(blob, filename) {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  window.URL.revokeObjectURL(url);
  document.body.removeChild(a);
}
