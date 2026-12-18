import React, { useState } from 'react';

interface ChampionAvatarProps {
  championId: string;
  name?: string;
  iconUrl?: string;
  size?: 'xs' | 'sm' | 'md' | 'lg';
  grayscale?: boolean;
  className?: string;
}

const SIZE_CLASSES: Record<NonNullable<ChampionAvatarProps['size']>, string> = {
  xs: 'w-6 h-6 text-[10px]',
  sm: 'w-8 h-8 text-xs',
  md: 'w-10 h-10 text-sm',
  lg: 'w-12 h-12 text-base',
};

export const ChampionAvatar: React.FC<ChampionAvatarProps> = ({
  championId,
  name,
  iconUrl,
  size = 'md',
  grayscale = false,
  className = '',
}) => {
  const [failed, setFailed] = useState(false);
  const label = name || championId;
  const initials = label.slice(0, 2).toUpperCase();

  if (!iconUrl || failed) {
    return (
      <div
        title={label}
        className={`${SIZE_CLASSES[size]} rounded bg-[#1B253B] border border-[#1E293B] flex items-center justify-center font-bold text-[#00AEEF] shrink-0 select-none ${
          grayscale ? 'opacity-50 grayscale' : ''
        } ${className}`}
      >
        {initials}
      </div>
    );
  }

  return (
    <img
      src={iconUrl}
      alt={label}
      title={label}
      loading="lazy"
      onError={() => setFailed(true)}
      className={`${SIZE_CLASSES[size]} rounded object-cover border border-[#1E293B] shrink-0 select-none ${
        grayscale ? 'grayscale opacity-50' : ''
      } ${className}`}
    />
  );
};
