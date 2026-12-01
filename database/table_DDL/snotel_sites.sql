DROP TABLE public.snotel_sites;

CREATE TABLE public.snotel_sites (
	station_triplet text NOT NULL,
	station_name text NOT NULL,
	county_name text NULL,
	huc text NULL,
	elevation int8 NULL,
	data_time_zone int8 NULL,
	shef_id text NULL,
	"operator" text NULL,
	begin_date timestamp NULL,
	end_date timestamp NULL,
	geometry public.geometry(point, 4326) NOT NULL
);
CREATE INDEX idx_geometry_transformed_12n ON public.snotel_sites USING gist (st_transform(geometry, 32612));
CREATE INDEX idx_geometry_transformed_13n ON public.snotel_sites USING gist (st_transform(geometry, 32613));
CREATE INDEX idx_snotel_sites_geometry ON public.snotel_sites USING gist (geometry);
CREATE INDEX snotel_sites_station_name_idx ON public.snotel_sites USING btree (station_name);